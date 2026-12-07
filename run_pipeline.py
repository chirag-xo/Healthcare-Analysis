"""
End-to-End Automated Analytical Pipeline for Healthcare RWE Analytics.

Usage:
    python run_pipeline.py
"""

from pathlib import Path
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.download_data import download_and_verify
from src.data_cleaning import run_data_cleaning
from src.database_setup import run_database_setup_and_queries
from src.exploratory_analysis import run_exploratory_analysis
from src.statistical_analysis import run_statistical_analysis
from src.predictive_modelling import run_predictive_modelling
from src.report_generation import run_report_generation


def main() -> None:
    t0 = time.time()
    print("=" * 70)
    print("HEALTHCARE RWE ANALYTICS PIPELINE")
    print("=" * 70)

    print("\n[1/7] Downloading and verifying UCI dataset...")
    download_and_verify(PROJECT_ROOT / "data" / "raw")

    print("\n[2/7] Cleaning data and engineering features...")
    run_data_cleaning(PROJECT_ROOT)

    print("\n[3/7] Building SQLite database and executing SQL cohort queries...")
    run_database_setup_and_queries(PROJECT_ROOT)

    print("\n[4/7] Running exploratory data analysis and generating charts...")
    run_exploratory_analysis(PROJECT_ROOT)

    print("\n[5/7] Running statistical hypothesis tests and logistic regression...")
    run_statistical_analysis(PROJECT_ROOT)

    print("\n[6/7] Training and evaluating patient-grouped predictive models...")
    run_predictive_modelling(PROJECT_ROOT)

    print("\n[7/7] Generating Tableau extracts, PDFs, Excel, and PowerPoint...")
    run_report_generation(PROJECT_ROOT)

    elapsed = time.time() - t0
    print("\n" + "=" * 70)
    print(f"PIPELINE COMPLETED SUCCESSFULLY IN {elapsed:.1f} SECONDS")
    print("=" * 70)


if __name__ == "__main__":
    main()
