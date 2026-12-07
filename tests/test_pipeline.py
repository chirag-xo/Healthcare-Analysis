"""
Automated Quality Assurance Tests for Healthcare RWE Analytics Pipeline.
"""

import json
import sqlite3
from pathlib import Path
import openpyxl
import pandas as pd
from pptx import Presentation

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_raw_and_cleaned_data():
    raw_df = pd.read_csv(PROJECT_ROOT / "data" / "raw" / "diabetic_data.csv", low_memory=False)
    assert raw_df.shape == (101766, 50)
    assert raw_df["encounter_id"].duplicated().sum() == 0

    clean_df = pd.read_csv(
        PROJECT_ROOT / "data" / "processed" / "cleaned_diabetic_data.csv",
        keep_default_na=False,
        na_values=[""],
        low_memory=False,
    )
    assert len(clean_df) == 99343
    assert clean_df["patient_nbr"].nunique() == 69990
    assert not clean_df["discharge_disposition_id"].isin([11, 13, 14, 19, 20, 21]).any()
    assert set(clean_df["readmitted_30d"].unique()) == {0, 1}
    assert "weight" not in clean_df.columns


def test_sqlite_database_and_sql_outputs():
    db_path = PROJECT_ROOT / "data" / "processed" / "healthcare_rwe.db"
    assert db_path.exists()
    conn = sqlite3.connect(db_path)
    try:
        enc_cnt = conn.execute("SELECT COUNT(*) FROM encounters").fetchone()[0]
        pat_cnt = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
        assert enc_cnt == 99343
        assert pat_cnt == 69990
    finally:
        conn.close()

    q1 = pd.read_csv(PROJECT_ROOT / "outputs" / "sql_cohort_analysis_q1.csv")
    assert q1.loc[0, "total_encounters"] == 99343
    assert q1.loc[0, "readmissions_30d"] == 11314


def test_statistical_and_model_outputs():
    stat_df = pd.read_csv(PROJECT_ROOT / "outputs" / "statistical_results.csv")
    assert len(stat_df) == 10
    assert stat_df["significant_at_0_05"].all()

    or_df = pd.read_csv(PROJECT_ROOT / "outputs" / "odds_ratios.csv")
    assert len(or_df) >= 20
    assert (or_df["adjusted_or"] > 0).all()

    metrics = json.loads((PROJECT_ROOT / "outputs" / "model_metrics.json").read_text())
    assert metrics["patient_overlap"] == 0
    assert metrics["train_encounters"] + metrics["test_encounters"] == 99343
    assert len(metrics["models"]) == 3
    rf = [m for m in metrics["models"] if "Random Forest" in m["model"]][0]
    assert rf["roc_auc"] > 0.60


def test_deliverables_and_visuals():
    expected_visuals = [
        "readmission_distribution.png",
        "age_group_analysis.png",
        "healthcare_utilization.png",
        "medication_analysis.png",
        "los_and_diagnoses_distribution.png",
        "missing_data_and_correlation.png",
        "odds_ratio_forest_plot.png",
        "roc_curve.png",
        "precision_recall_curve.png",
        "confusion_matrix.png",
        "calibration_and_importance.png",
    ]
    for v in expected_visuals:
        p = PROJECT_ROOT / "visuals" / v
        assert p.exists() and p.stat().st_size > 10_000, f"Missing or empty visual: {v}"

    # Dashboard extracts
    assert (PROJECT_ROOT / "dashboard" / "tableau_data.csv").exists()
    assert (PROJECT_ROOT / "dashboard" / "cohort_summary.csv").exists()
    assert (PROJECT_ROOT / "dashboard" / "dashboard_preview.png").exists()
    assert not list((PROJECT_ROOT / "dashboard").glob("*.twb*"))

    # PDFs
    for pdf_name in ["executive_summary.pdf", "key_findings.pdf"]:
        pdf_path = PROJECT_ROOT / "reports" / pdf_name
        assert pdf_path.exists() and pdf_path.read_bytes().startswith(b"%PDF")

    # Excel
    wb = openpyxl.load_workbook(PROJECT_ROOT / "reports" / "healthcare_analysis.xlsx")
    assert len(wb.sheetnames) == 8

    # PowerPoint
    prs = Presentation(PROJECT_ROOT / "reports" / "executive_presentation.pptx")
    assert len(prs.slides) == 5
