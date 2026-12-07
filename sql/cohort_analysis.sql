-- Cohort Analysis: Overall, Demographic, and Patient-Level vs Encounter-Level Metrics

-- 1. Overall 30-day readmission rate (Encounter-level vs Patient-level)
WITH encounter_summary AS (
    SELECT
        COUNT(*) AS total_encounters,
        COUNT(DISTINCT patient_nbr) AS unique_patients,
        SUM(readmitted_30d) AS readmissions_30d,
        ROUND(100.0 * SUM(readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS encounter_readmission_rate_pct,
        ROUND(AVG(los_days), 2) AS avg_los_days,
        ROUND(AVG(total_prior_utilization), 2) AS avg_prior_utilization
    FROM encounters
),
patient_summary AS (
    SELECT
        COUNT(*) AS total_patients,
        SUM(ever_readmitted_30d) AS patients_ever_readmitted_30d,
        ROUND(100.0 * SUM(ever_readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS patient_readmission_rate_pct
    FROM patients
)
SELECT
    e.total_encounters,
    e.unique_patients,
    e.readmissions_30d,
    e.encounter_readmission_rate_pct,
    p.patients_ever_readmitted_30d,
    p.patient_readmission_rate_pct,
    e.avg_los_days,
    e.avg_prior_utilization
FROM encounter_summary e
CROSS JOIN patient_summary p;

-- 2. Readmission rate by age group
SELECT
    age_group,
    COUNT(*) AS encounter_count,
    COUNT(DISTINCT patient_nbr) AS unique_patients,
    SUM(readmitted_30d) AS readmissions_30d,
    ROUND(100.0 * SUM(readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS readmission_rate_30d_pct,
    ROUND(AVG(los_days), 2) AS avg_los_days
FROM encounters
GROUP BY age_group
HAVING COUNT(*) >= 50
ORDER BY age_group;

-- 3. Readmission rate by gender
SELECT
    p.gender,
    COUNT(*) AS encounter_count,
    COUNT(DISTINCT e.patient_nbr) AS unique_patients,
    SUM(e.readmitted_30d) AS readmissions_30d,
    ROUND(100.0 * SUM(e.readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS readmission_rate_30d_pct
FROM encounters e
JOIN patients p ON e.patient_nbr = p.patient_nbr
GROUP BY p.gender
HAVING COUNT(*) >= 50
ORDER BY readmission_rate_30d_pct DESC;
