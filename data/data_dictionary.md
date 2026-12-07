# Data Dictionary — Diabetes 130-US Hospitals (1999–2008)

## Dataset Overview
- **Source:** [UCI Machine Learning Repository — Dataset 296](https://archive.ics.uci.edu/dataset/296/diabetes-130-us-hospitals-for-years-1999-2008)
- **Citation:** Strack et al. (2014), *BioMed Research International*, 781670.
- **License:** CC BY 4.0
- **Raw Dimensions:** 101,766 encounters across 50 columns (71,518 unique patients).
- **Analytical Cohort:** 99,343 encounters (69,990 unique patients) after excluding 2,423 encounters with expired or hospice discharge dispositions (`discharge_disposition_id` in `{11, 13, 14, 19, 20, 21}`).

## Target Variables
| Variable | Type | Description |
| :--- | :--- | :--- |
| `readmitted` | Categorical | Original 3-category outcome: `<30` (within 30 days), `>30` (after 30 days), `NO` (no recorded readmission). |
| `readmitted_30d` | Binary (0/1) | Primary target: `1` if `readmitted == '<30'`, `0` if `>30` or `NO`. **Important:** `0` indicates either readmission after 30 days or no recorded readmission within the 130-hospital network during the study window—not confirmed absence of readmission elsewhere. |
| `readmitted_any` | Binary (0/1) | `1` if `readmitted != 'NO'`, `0` otherwise. |

## Identifiers & Encounter Sequence
| Variable | Type | Description |
| :--- | :--- | :--- |
| `encounter_id` | Integer | Unique identifier of a hospital encounter. |
| `patient_nbr` | Integer | Unique identifier of a patient (patients may have multiple encounters). |
| `encounter_seq` | Integer | Chronological/ID-ordered encounter sequence number per patient within the analytical cohort. |
| `patient_total_encounters` | Integer | Total number of analytical encounters observed for that patient. |

## Demographics
| Variable | Type | Description |
| :--- | :--- | :--- |
| `race` | Categorical | Patient race (`Caucasian`, `AfricanAmerican`, `Hispanic`, `Asian`, `Other`, `Missing`). |
| `gender` | Categorical | Patient gender (`Female`, `Male`, `Unknown`). |
| `age` / `age_group` | Ordinal | 10-year age bracket from `[0-10)` to `[90-100)`. |
| `age_cohort` | Categorical | Grouped age cohort (`<30`, `30-49`, `50-69`, `70+`). |

## Admission, Discharge & Utilization
| Variable | Type | Description |
| :--- | :--- | :--- |
| `admission_type_id` | Integer | Raw admission type code (mapped in `IDS_mapping.csv`). |
| `admission_type_group` | Categorical | Grouped admission type (`Emergency`, `Urgent`, `Elective`, `Newborn`, `Trauma Center`, `Other/Unknown`). |
| `discharge_disposition_id` | Integer | Raw discharge disposition code. |
| `discharge_disposition_group` | Categorical | Grouped discharge destination (`Home`, `Home Health/IV`, `Post-Acute/SNF/Rehab`, `Short-Term Hospital`, `Left AMA`, `Other/Unknown`). |
| `admission_source_id` | Integer | Raw admission source code. |
| `admission_source_group` | Categorical | Grouped admission source (`Emergency Room`, `Referral`, `Transfer`, `Other/Unknown`). |
| `time_in_hospital` / `los_days` | Integer | Length of hospital stay in days (1–14). |
| `los_category` | Categorical | Grouped length of stay (`1-2 days`, `3-5 days`, `6-9 days`, `10+ days`). |
| `number_inpatient` | Integer | Number of inpatient visits by the patient in the year preceding the encounter. |
| `number_outpatient` | Integer | Number of outpatient visits in the preceding year. |
| `number_emergency` | Integer | Number of emergency visits in the preceding year. |
| `total_prior_utilization` | Integer | Sum of `number_inpatient + number_outpatient + number_emergency`. |
| `prior_inpatient_cat` | Categorical | Prior inpatient visits grouped (`0`, `1`, `2+`). |
| `prior_emergency_cat` | Categorical | Prior emergency visits grouped (`0`, `1`, `2+`). |

## Clinical, Lab & Diagnosis Variables
| Variable | Type | Description |
| :--- | :--- | :--- |
| `num_lab_procedures` | Integer | Number of lab tests performed during the encounter. |
| `num_procedures` | Integer | Number of non-lab procedures performed during the encounter. |
| `num_medications` | Integer | Number of distinct generic medications administered during the encounter. |
| `number_diagnoses` | Integer | Number of diagnoses entered into the system. |
| `diag_1`, `diag_2`, `diag_3` | String | Primary, secondary, and additional ICD-9 diagnosis codes. |
| `primary_diag_cat`, `secondary_diag_cat`, `tertiary_diag_cat` | Categorical | Clinical ICD-9 groupings (`Circulatory`, `Respiratory`, `Digestive`, `Diabetes`, `Injury`, `Musculoskeletal`, `Genitourinary`, `Neoplasms`, `External/Supplemental`, `Other`, `Missing`). |
| `max_glu_serum` / `glu_serum_status` | Categorical | Glucose serum test result (`None` = not measured, `Norm`, `>200`, `>300`). |
| `A1Cresult` / `hba1c_status` | Categorical | HbA1c test result (`None` = not measured, `Norm`, `>7`, `>8`). |
| `hba1c_measured` | Binary (0/1) | `1` if HbA1c was measured (`A1Cresult != 'None'`), `0` otherwise. |

## Medication & Treatment Variables
| Variable | Type | Description |
| :--- | :--- | :--- |
| `insulin` / `insulin_status` | Categorical | Insulin dosage change during encounter (`No`, `Steady`, `Up`, `Down`). |
| `insulin_prescribed` | Binary (0/1) | `1` if `insulin != 'No'`, `0` otherwise. |
| `change` / `med_change_label` | Categorical | Whether diabetes medication was changed (`Ch`/`Yes` vs `No`). |
| `med_change` | Binary (0/1) | `1` if `change == 'Ch'`, `0` otherwise. |
| `diabetesMed` / `diabetes_med_prescribed` | Binary/Cat | Whether any diabetes medication was prescribed (`Yes`/`1` vs `No`/`0`). |
| `active_diabetes_med_count` | Integer | Count of active diabetes medications (out of 23 tracked agents) with status != `'No'`. |
| `weight` | Dropped | Dropped from analytical dataset due to 96.86% missingness in raw data. |
