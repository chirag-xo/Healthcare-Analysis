-- Readmission Analysis: Length of Stay, Insulin Treatment, and Medication Changes

-- 6. Readmission rate by length of hospital stay
SELECT
    los_category,
    COUNT(*) AS encounter_count,
    SUM(readmitted_30d) AS readmissions_30d,
    ROUND(100.0 * SUM(readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS readmission_rate_30d_pct,
    ROUND(AVG(num_medications), 2) AS avg_medications,
    ROUND(AVG(number_diagnoses), 2) AS avg_diagnoses
FROM encounters
GROUP BY los_category
ORDER BY
    CASE los_category
        WHEN '1-2 days' THEN 1
        WHEN '3-5 days' THEN 2
        WHEN '6-9 days' THEN 3
        ELSE 4
    END;

-- 7. Readmission rate by insulin treatment status
SELECT
    insulin_status,
    COUNT(*) AS encounter_count,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS share_of_encounters_pct,
    SUM(readmitted_30d) AS readmissions_30d,
    ROUND(100.0 * SUM(readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS readmission_rate_30d_pct
FROM encounters
GROUP BY insulin_status
ORDER BY readmission_rate_30d_pct DESC;

-- 8. Readmission rate by medication changes
SELECT
    med_change_label AS medication_changed,
    COUNT(*) AS encounter_count,
    SUM(readmitted_30d) AS readmissions_30d,
    ROUND(100.0 * SUM(readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS readmission_rate_30d_pct,
    ROUND(AVG(active_diabetes_med_count), 2) AS avg_active_diabetes_meds
FROM encounters
GROUP BY med_change_label
ORDER BY readmission_rate_30d_pct DESC;
