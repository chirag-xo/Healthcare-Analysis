-- Healthcare Utilization: Prior Inpatient, Emergency, and Cohort Utilization

-- 4. Readmission rate by prior inpatient admissions
SELECT
    prior_inpatient_cat AS prior_inpatient_visits,
    COUNT(*) AS encounter_count,
    COUNT(DISTINCT patient_nbr) AS unique_patients,
    SUM(readmitted_30d) AS readmissions_30d,
    ROUND(100.0 * SUM(readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS readmission_rate_30d_pct,
    ROUND(AVG(los_days), 2) AS avg_los_days
FROM encounters
GROUP BY prior_inpatient_cat
ORDER BY
    CASE prior_inpatient_cat
        WHEN '0' THEN 1
        WHEN '1' THEN 2
        ELSE 3
    END;

-- 5. Readmission rate by prior emergency visits
SELECT
    prior_emergency_cat AS prior_emergency_visits,
    COUNT(*) AS encounter_count,
    COUNT(DISTINCT patient_nbr) AS unique_patients,
    SUM(readmitted_30d) AS readmissions_30d,
    ROUND(100.0 * SUM(readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS readmission_rate_30d_pct
FROM encounters
GROUP BY prior_emergency_cat
ORDER BY
    CASE prior_emergency_cat
        WHEN '0' THEN 1
        WHEN '1' THEN 2
        ELSE 3
    END;

-- 9. Healthcare utilization across patient cohorts (Age Cohort x Prior Inpatient)
SELECT
    age_cohort,
    prior_inpatient_cat,
    COUNT(*) AS encounter_count,
    ROUND(AVG(number_inpatient), 2) AS avg_inpatient,
    ROUND(AVG(number_emergency), 2) AS avg_emergency,
    ROUND(AVG(number_outpatient), 2) AS avg_outpatient,
    ROUND(AVG(los_days), 2) AS avg_los_days,
    ROUND(100.0 * SUM(readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS readmission_rate_30d_pct
FROM encounters
GROUP BY age_cohort, prior_inpatient_cat
HAVING COUNT(*) >= 100
ORDER BY age_cohort, prior_inpatient_cat;
