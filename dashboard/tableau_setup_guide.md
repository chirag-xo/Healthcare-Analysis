# Tableau Interactive Dashboard Setup Guide

> **Note:** No Tableau workbook (`.twb`/`.twbx`) was fabricated because Tableau Desktop is not installed in this execution environment. Use the prepared datasets (`tableau_data.csv` and `cohort_summary.csv`) and the step-by-step instructions below to build the interactive dashboard in Tableau Desktop or Tableau Public in ~15 minutes.

## 1. Data Connection
1. Open **Tableau Desktop** or **Tableau Public**.
2. Connect to **Text File** and select `dashboard/tableau_data.csv` (99,343 rows).
3. Verify data types:
   - `Encounter_ID`, `Patient_ID`: String or Whole Number (Dimension)
   - `Readmitted_30d_Flag`, `Encounter_Count`, `Length_of_Stay_Days`, `Prior_Inpatient_Visits`: Whole Number (Measure)

## 2. Required Calculated Fields
Create these calculated fields via **Analysis > Create Calculated Field**:
- **30-Day Readmission Rate**:
  ```tableau
  SUM([Readmitted_30d_Flag]) / SUM([Encounter_Count])
  ```
  *(Format as Percentage with 2 decimal places)*
- **Unique Patients**:
  ```tableau
  COUNTD([Patient_ID])
  ```
- **Elevated Risk Flag**:
  ```tableau
  IF [30-Day Readmission Rate] > 0.15 THEN "Elevated Risk (>15%)" ELSE "Standard Risk" END
  ```

## 3. Color Palette
- **Primary Navy:** `#1B365D`
- **Primary Teal:** `#008080`
- **Elevated Risk Red:** `#C0392B`
- **Neutral Grey:** `#E5E7EB`

## 4. Worksheets to Build
1. **KPI Banner (`KPI_Summary`)**: Place `SUM(Encounter_Count)`, `Unique Patients`, `30-Day Readmission Rate`, `AVG(Length_of_Stay_Days)`, and `AVG(Total_Prior_Utilization)` on Text.
2. **Age Group Readmission (`Age_Analysis`)**: Columns: `Age_Group` | Rows: `30-Day Readmission Rate` (Bar, Teal `#008080`). Add reference line at Average (`11.39%`).
3. **Outcome Breakdown (`Outcome_Donut`)**: Marks: Pie | Color: `Readmitted_Category` | Angle: `SUM(Encounter_Count)`.
4. **Utilization Risk (`Utilization_Bar`)**: Columns: `30-Day Readmission Rate` | Rows: `Prior_Inpatient_Category`, `LOS_Category` | Color: `Elevated Risk Flag`.
5. **Cohort Table (`High_Risk_Cohorts`)**: Connect `dashboard/cohort_summary.csv` as a second data source. Rows: `Age_Cohort`, `Prior_Inpatient_Category`, `Discharge_Disposition`, `Insulin_Status` | Text: `Encounter_Count`, `Readmission_Rate_30d_Pct` | Filter: `Encounter_Count >= 200`.

## 5. Dashboard Assembly & Publishing
- Set Dashboard Size to **Fixed Size: 1400 x 900 px**.
- Arrange in a 4-section grid matching `dashboard/dashboard_preview.png`.
- Add global filters applied to all worksheets using `tableau_data.csv`: `Age_Cohort`, `Gender`, `Insulin_Status`, `Admission_Type`.
- Publish via **Server > Tableau Public > Save to Tableau Public**.
