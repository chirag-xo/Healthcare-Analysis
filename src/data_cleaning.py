"""
Phase 1: Data Cleaning, Validation, and Feature Engineering
for the Diabetes 130-US Hospitals (1999-2008) dataset.
"""

from pathlib import Path
import numpy as np
import pandas as pd


EXPIRED_OR_HOSPICE_DISCHARGE_IDS = {11, 13, 14, 19, 20, 21}

DIABETES_MED_COLUMNS = [
    "metformin", "repaglinide", "nateglinide", "chlorpropamide",
    "glimepiride", "acetohexamide", "glipizide", "glyburide",
    "tolbutamide", "pioglitazone", "rosiglitazone", "acarbose",
    "miglitol", "troglitazone", "tolazamide", "examide",
    "citoglipton", "insulin", "glyburide-metformin", "glipizide-metformin",
    "glimepiride-pioglitazone", "metformin-rosiglitazone",
    "metformin-pioglitazone",
]

AGE_ORDER = [
    "[0-10)", "[10-20)", "[20-30)", "[30-40)", "[40-50)",
    "[50-60)", "[60-70)", "[70-80)", "[80-90)", "[90-100)",
]


def categorize_icd9(code: str) -> str:
    """Map an ICD-9 diagnosis code string into a clinical category."""
    if pd.isna(code) or str(code).strip() in ("", "?"):
        return "Missing"
    s = str(code).strip()
    if s.startswith(("V", "E")):
        return "External/Supplemental"
    try:
        num = float(s)
    except ValueError:
        return "Other"

    if 390 <= num <= 459 or num == 785:
        return "Circulatory"
    if 460 <= num <= 519 or num == 786:
        return "Respiratory"
    if 520 <= num <= 579 or num == 787:
        return "Digestive"
    if 250 <= num < 251:
        return "Diabetes"
    if 800 <= num <= 999:
        return "Injury"
    if 710 <= num <= 739:
        return "Musculoskeletal"
    if 580 <= num <= 629 or num == 788:
        return "Genitourinary"
    if 140 <= num <= 239:
        return "Neoplasms"
    return "Other"


def map_admission_type(val: int) -> str:
    mapping = {
        1: "Emergency",
        2: "Urgent",
        3: "Elective",
        4: "Newborn",
        7: "Trauma Center",
    }
    return mapping.get(val, "Other/Unknown")


def map_discharge_disposition(val: int) -> str:
    if val == 1:
        return "Home"
    if val in (6, 8):
        return "Home Health/IV"
    if val in (3, 4, 5, 15, 22, 23, 24):
        return "Post-Acute/SNF/Rehab"
    if val == 2:
        return "Short-Term Hospital"
    if val == 7:
        return "Left AMA"
    return "Other/Unknown"


def map_admission_source(val: int) -> str:
    if val == 7:
        return "Emergency Room"
    if val in (1, 2, 3):
        return "Referral"
    if val in (4, 5, 6, 10, 18, 19, 22, 25, 26):
        return "Transfer"
    return "Other/Unknown"


def map_age_cohort(age_str: str) -> str:
    if age_str in ("[0-10)", "[10-20)", "[20-30)"):
        return "<30"
    if age_str in ("[30-40)", "[40-50)"):
        return "30-49"
    if age_str in ("[50-60)", "[60-70)"):
        return "50-69"
    return "70+"


def run_data_cleaning(project_root: Path | None = None) -> dict:
    """Execute Phase 1 data cleaning and save processed outputs."""
    if project_root is None:
        project_root = Path(__file__).resolve().parent.parent

    raw_path = project_root / "data" / "raw" / "diabetic_data.csv"
    processed_dir = project_root / "data" / "processed"
    outputs_dir = project_root / "outputs"
    processed_dir.mkdir(parents=True, exist_ok=True)
    outputs_dir.mkdir(parents=True, exist_ok=True)

    # Read raw data preserving literal "None" in A1Cresult and max_glu_serum,
    # while treating "?" and empty strings as NaN.
    df_raw = pd.read_csv(
        raw_path,
        na_values=["?", ""],
        keep_default_na=False,
        low_memory=False,
    )

    raw_rows, raw_cols = df_raw.shape
    raw_patients = int(df_raw["patient_nbr"].nunique())
    dup_encounters = int(df_raw["encounter_id"].duplicated().sum())

    # 1. Missing-value summary on raw dataset
    missing_records = []
    for col in df_raw.columns:
        n_miss = int(df_raw[col].isna().sum())
        pct_miss = round(100.0 * n_miss / raw_rows, 2)
        n_unique = int(df_raw[col].nunique(dropna=True))
        missing_records.append({
            "column_name": col,
            "dtype": str(df_raw[col].dtype),
            "missing_count": n_miss,
            "missing_pct": pct_miss,
            "unique_values": n_unique,
        })
    dq_df = pd.DataFrame(missing_records).sort_values(
        by="missing_pct", ascending=False
    )
    dq_df.to_csv(outputs_dir / "data_quality_report.csv", index=False)

    # 2. Cohort inclusion / exclusion
    expired_hospice_mask = df_raw["discharge_disposition_id"].isin(
        EXPIRED_OR_HOSPICE_DISCHARGE_IDS
    )
    n_excluded_expired_hospice = int(expired_hospice_mask.sum())

    df = df_raw.loc[~expired_hospice_mask].copy()
    clean_rows = len(df)
    clean_patients = int(df["patient_nbr"].nunique())

    cohort_flow = pd.DataFrame([
        {
            "step": "1. Raw UCI Dataset",
            "encounters": raw_rows,
            "unique_patients": raw_patients,
            "excluded_encounters": 0,
            "rationale": "All hospital encounters (1999-2008) across 130 US hospitals",
        },
        {
            "step": "2. Exclude Expired / Hospice Discharges",
            "encounters": clean_rows,
            "unique_patients": clean_patients,
            "excluded_encounters": n_excluded_expired_hospice,
            "rationale": (
                "Excluded discharge_disposition_id in {11, 13, 14, 19, 20, 21} "
                "because 30-day readmission is not observable/meaningful"
            ),
        },
    ])
    cohort_flow.to_csv(outputs_dir / "cohort_flow.csv", index=False)

    # 3. Clean categorical fields
    df["race"] = df["race"].fillna("Missing")
    df["gender"] = df["gender"].replace({"Unknown/Invalid": "Unknown"})
    df["payer_code"] = df["payer_code"].fillna("Missing")
    df["medical_specialty"] = df["medical_specialty"].fillna("Missing")

    # 4. Target variables
    df["readmitted_30d"] = (df["readmitted"] == "<30").astype(int)
    df["readmitted_any"] = (df["readmitted"] != "NO").astype(int)

    # 5. Feature engineering
    df["age_group"] = pd.Categorical(df["age"], categories=AGE_ORDER, ordered=True)
    df["age_cohort"] = df["age"].apply(map_age_cohort)

    df["los_days"] = df["time_in_hospital"].astype(int)
    df["los_category"] = pd.cut(
        df["los_days"],
        bins=[0, 2, 5, 9, 100],
        labels=["1-2 days", "3-5 days", "6-9 days", "10+ days"],
    ).astype(str)

    df["total_prior_utilization"] = (
        df["number_inpatient"] + df["number_outpatient"] + df["number_emergency"]
    )
    df["prior_inpatient_cat"] = np.where(
        df["number_inpatient"] == 0, "0",
        np.where(df["number_inpatient"] == 1, "1", "2+")
    )
    df["prior_emergency_cat"] = np.where(
        df["number_emergency"] == 0, "0",
        np.where(df["number_emergency"] == 1, "1", "2+")
    )

    df["admission_type_group"] = df["admission_type_id"].apply(map_admission_type)
    df["discharge_disposition_group"] = df["discharge_disposition_id"].apply(
        map_discharge_disposition
    )
    df["admission_source_group"] = df["admission_source_id"].apply(
        map_admission_source
    )

    df["primary_diag_cat"] = df["diag_1"].apply(categorize_icd9)
    df["secondary_diag_cat"] = df["diag_2"].apply(categorize_icd9)
    df["tertiary_diag_cat"] = df["diag_3"].apply(categorize_icd9)

    df["insulin_status"] = df["insulin"]
    df["insulin_prescribed"] = (df["insulin"] != "No").astype(int)
    df["med_change"] = (df["change"] == "Ch").astype(int)
    df["med_change_label"] = np.where(df["med_change"] == 1, "Yes", "No")
    df["diabetes_med_prescribed"] = (df["diabetesMed"] == "Yes").astype(int)

    # Count active diabetes medications (out of 23 listed medication columns)
    df["active_diabetes_med_count"] = (
        df[DIABETES_MED_COLUMNS].ne("No").sum(axis=1)
    )

    df["hba1c_status"] = df["A1Cresult"]
    df["hba1c_measured"] = (df["A1Cresult"] != "None").astype(int)
    df["glu_serum_status"] = df["max_glu_serum"]

    # Encounter sequence per patient (ordered by encounter_id)
    df = df.sort_values(["patient_nbr", "encounter_id"]).reset_index(drop=True)
    df["encounter_seq"] = df.groupby("patient_nbr").cumcount() + 1
    df["patient_total_encounters"] = df.groupby("patient_nbr")[
        "encounter_id"
    ].transform("count")

    # Drop weight column (96.86% missing) from analytical dataset
    if "weight" in df.columns:
        df = df.drop(columns=["weight"])

    cleaned_path = processed_dir / "cleaned_diabetic_data.csv"
    df.to_csv(cleaned_path, index=False)

    # 6. Before-and-after summary
    before_after = pd.DataFrame([
        {"metric": "Total Encounters", "raw": raw_rows, "cleaned": clean_rows},
        {"metric": "Unique Patients", "raw": raw_patients, "cleaned": clean_patients},
        {"metric": "Columns", "raw": raw_cols, "cleaned": df.shape[1]},
        {"metric": "Duplicate Encounter IDs", "raw": dup_encounters, "cleaned": int(df["encounter_id"].duplicated().sum())},
        {
            "metric": "30-Day Readmission Rate (%)",
            "raw": round(100.0 * (df_raw["readmitted"] == "<30").mean(), 2),
            "cleaned": round(100.0 * df["readmitted_30d"].mean(), 2),
        },
        {
            "metric": "Mean Length of Stay (days)",
            "raw": round(float(df_raw["time_in_hospital"].mean()), 2),
            "cleaned": round(float(df["los_days"].mean()), 2),
        },
    ])
    before_after.to_csv(outputs_dir / "before_after_cleaning.csv", index=False)

    summary = {
        "raw_rows": raw_rows,
        "raw_cols": raw_cols,
        "raw_patients": raw_patients,
        "excluded_expired_hospice": n_excluded_expired_hospice,
        "clean_rows": clean_rows,
        "clean_cols": int(df.shape[1]),
        "clean_patients": clean_patients,
        "readmitted_30d_count": int(df["readmitted_30d"].sum()),
        "readmitted_30d_rate_pct": round(100.0 * df["readmitted_30d"].mean(), 2),
        "cleaned_path": str(cleaned_path),
    }
    print(
        f"Cleaning complete: {raw_rows:,} -> {clean_rows:,} encounters "
        f"({clean_patients:,} unique patients). "
        f"30-day readmission rate: {summary['readmitted_30d_rate_pct']}%."
    )
    return summary


if __name__ == "__main__":
    run_data_cleaning()
