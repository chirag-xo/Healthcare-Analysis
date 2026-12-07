"""
Download and verify the Diabetes 130-US Hospitals (1999-2008) dataset
from the official UCI Machine Learning Repository.
"""

import json
import zipfile
from pathlib import Path
import requests
import pandas as pd


UCI_ZIP_URL = (
    "https://archive.ics.uci.edu/static/public/296/"
    "diabetes+130-us+hospitals+for+years+1999-2008.zip"
)
UCI_PAGE_URL = (
    "https://archive.ics.uci.edu/dataset/296/"
    "diabetes-130-us-hospitals-for-years-1999-2008"
)


def download_and_verify(raw_dir: Path | None = None) -> dict:
    """Download the UCI Diabetes 130-US Hospitals dataset and verify schema."""
    if raw_dir is None:
        raw_dir = Path(__file__).resolve().parent / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    zip_path = raw_dir / "diabetes_130_us_hospitals.zip"
    data_csv = raw_dir / "diabetic_data.csv"
    mapping_csv = raw_dir / "IDS_mapping.csv"

    if not data_csv.exists() or not mapping_csv.exists():
        print(f"Downloading dataset from {UCI_ZIP_URL} ...")
        resp = requests.get(UCI_ZIP_URL, timeout=120)
        resp.raise_for_status()
        zip_path.write_bytes(resp.content)
        print(f"Saved archive ({zip_path.stat().st_size:,} bytes) to {zip_path}")

        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(raw_dir)
        print(f"Extracted files to {raw_dir}")
    else:
        print(f"Raw files already present in {raw_dir}; skipping download.")

    if not data_csv.exists():
        raise FileNotFoundError(f"Expected {data_csv} after extraction.")

    df = pd.read_csv(data_csv, low_memory=False)
    n_rows, n_cols = df.shape
    if n_rows != 101766 or n_cols != 50:
        raise ValueError(
            f"Unexpected dataset dimensions: {(n_rows, n_cols)}, expected (101766, 50)."
        )

    metadata = {
        "title": "Diabetes 130-US Hospitals for Years 1999-2008",
        "source_url": UCI_PAGE_URL,
        "download_url": UCI_ZIP_URL,
        "license": "CC BY 4.0 (Creative Commons Attribution 4.0 International)",
        "citation": (
            "Strack, B., DeShazo, J. P., Gennings, C., Olmo, J. L., Ventura, S., "
            "Cios, K. J., & Clore, J. N. (2014). Impact of HbA1c Measurement on "
            "Hospital Readmission Rates: Analysis of 70,000 Clinical Database "
            "Patient Records. BioMed Research International, 2014, 781670."
        ),
        "rows": int(n_rows),
        "columns": int(n_cols),
        "column_names": df.columns.tolist(),
        "unique_patients": int(df["patient_nbr"].nunique()),
        "unique_encounters": int(df["encounter_id"].nunique()),
        "mapping_file_present": mapping_csv.exists(),
    }

    meta_path = raw_dir / "dataset_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(
        f"Verified diabetic_data.csv: {n_rows:,} encounters, {n_cols} columns, "
        f"{metadata['unique_patients']:,} unique patients."
    )
    return metadata


if __name__ == "__main__":
    download_and_verify()
