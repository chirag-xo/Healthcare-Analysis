"""
Phase 2: SQLite Relational Database Setup & SQL Cohort Query Execution.
"""

import json
import sqlite3
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data_cleaning import (
    map_admission_source,
    map_admission_type,
    map_discharge_disposition,
)


def parse_ids_mapping(mapping_path: Path) -> dict[str, pd.DataFrame]:
    """Parse IDS_mapping.csv into three lookup DataFrames."""
    sections = {}
    current_name = None
    current_rows = []

    for line in mapping_path.read_text(encoding="utf-8").splitlines():
        line_stripped = line.strip()
        if not line_stripped or line_stripped == ",":
            continue
        if line_stripped.startswith("admission_type_id,"):
            if current_name and current_rows:
                sections[current_name] = current_rows
            current_name = "admission_type"
            current_rows = []
        elif line_stripped.startswith("discharge_disposition_id,"):
            if current_name and current_rows:
                sections[current_name] = current_rows
            current_name = "discharge_disposition"
            current_rows = []
        elif line_stripped.startswith("admission_source_id,"):
            if current_name and current_rows:
                sections[current_name] = current_rows
            current_name = "admission_source"
            current_rows = []
        else:
            parts = line_stripped.split(",", 1)
            if len(parts) == 2 and parts[0].strip().isdigit():
                current_rows.append(
                    (int(parts[0].strip()), parts[1].strip().strip('"'))
                )

    if current_name and current_rows:
        sections[current_name] = current_rows

    dfs = {}
    dfs["dim_admission_type"] = pd.DataFrame(
        sections["admission_type"], columns=["admission_type_id", "description"]
    )
    dfs["dim_admission_type"]["admission_type_group"] = dfs["dim_admission_type"][
        "admission_type_id"
    ].apply(map_admission_type)

    dfs["dim_discharge_disposition"] = pd.DataFrame(
        sections["discharge_disposition"],
        columns=["discharge_disposition_id", "description"],
    )
    dfs["dim_discharge_disposition"]["discharge_disposition_group"] = dfs[
        "dim_discharge_disposition"
    ]["discharge_disposition_id"].apply(map_discharge_disposition)

    dfs["dim_admission_source"] = pd.DataFrame(
        sections["admission_source"], columns=["admission_source_id", "description"]
    )
    dfs["dim_admission_source"]["admission_source_group"] = dfs[
        "dim_admission_source"
    ]["admission_source_id"].apply(map_admission_source)

    return dfs


def split_sql_statements(sql_text: str) -> list[str]:
    """Split a .sql file into individual executable statements."""
    statements = []
    current = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--") and not current:
            continue
        current.append(line)
        if stripped.endswith(";"):
            stmt = "\n".join(current).strip()
            if stmt:
                statements.append(stmt)
            current = []
    return statements


def run_database_setup_and_queries(project_root: Path | None = None) -> dict:
    """Create SQLite DB, load relational tables, and run all SQL scripts."""
    if project_root is None:
        project_root = Path(__file__).resolve().parent.parent

    cleaned_path = project_root / "data" / "processed" / "cleaned_diabetic_data.csv"
    mapping_path = project_root / "data" / "raw" / "IDS_mapping.csv"
    db_path = project_root / "data" / "processed" / "healthcare_rwe.db"
    sql_dir = project_root / "sql"
    outputs_dir = project_root / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(cleaned_path, keep_default_na=False, na_values=[""], low_memory=False)
    lookups = parse_ids_mapping(mapping_path)

    # Patient-level table (one row per unique patient_nbr)
    patients_df = (
        df.sort_values(["patient_nbr", "encounter_id"])
        .groupby("patient_nbr", as_index=False)
        .agg(
            race=("race", "first"),
            gender=("gender", "first"),
            index_age_group=("age_group", "first"),
            patient_total_encounters=("encounter_id", "count"),
            ever_readmitted_30d=("readmitted_30d", "max"),
        )
    )

    encounter_cols = [
        "encounter_id", "patient_nbr", "age_group", "age_cohort",
        "admission_type_id", "discharge_disposition_id", "admission_source_id",
        "los_days", "los_category", "number_inpatient", "number_outpatient",
        "number_emergency", "total_prior_utilization", "prior_inpatient_cat",
        "prior_emergency_cat", "num_lab_procedures", "num_procedures",
        "num_medications", "number_diagnoses", "primary_diag_cat",
        "hba1c_status", "hba1c_measured", "glu_serum_status",
        "insulin_status", "insulin_prescribed", "med_change",
        "med_change_label", "diabetes_med_prescribed",
        "active_diabetes_med_count", "readmitted", "readmitted_30d",
        "readmitted_any", "encounter_seq",
    ]
    encounters_df = df[encounter_cols].copy()

    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")

        for table_name, table_df in lookups.items():
            table_df.to_sql(table_name, conn, if_exists="replace", index=False)

        patients_df.to_sql("patients", conn, if_exists="replace", index=False)
        encounters_df.to_sql("encounters", conn, if_exists="replace", index=False)

        # Add indexes for fast analytical queries
        conn.execute("CREATE INDEX idx_enc_patient ON encounters(patient_nbr);")
        conn.execute("CREATE INDEX idx_enc_readm ON encounters(readmitted_30d);")
        conn.execute("CREATE INDEX idx_enc_age ON encounters(age_group);")
        conn.execute("CREATE INDEX idx_pat_nbr ON patients(patient_nbr);")
        conn.commit()

        sql_files = [
            "cohort_analysis.sql",
            "readmission_analysis.sql",
            "healthcare_utilization.sql",
            "patient_segmentation.sql",
        ]

        query_results = {}
        for sql_file in sql_files:
            sql_path = sql_dir / sql_file
            statements = split_sql_statements(sql_path.read_text(encoding="utf-8"))
            stem = sql_path.stem
            for idx, stmt in enumerate(statements, start=1):
                res_df = pd.read_sql_query(stmt, conn)
                out_name = f"sql_{stem}_q{idx}.csv"
                res_df.to_csv(outputs_dir / out_name, index=False)
                query_results[out_name] = res_df.to_dict(orient="records")
                print(f"Executed {sql_file} query #{idx} -> {out_name} ({len(res_df)} rows)")

    finally:
        conn.close()

    summary_path = outputs_dir / "sql_results_summary.json"
    summary_path.write_text(json.dumps(query_results, indent=2), encoding="utf-8")
    return {"db_path": str(db_path), "queries_executed": len(query_results), "results": query_results}


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    run_database_setup_and_queries()
