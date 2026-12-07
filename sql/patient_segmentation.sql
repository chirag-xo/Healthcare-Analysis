-- Patient Segmentation: Highest Observed Readmission-Rate Cohorts (with Sample-Size Thresholds)

-- 10. Top 15 highest observed 30-day readmission-rate cohorts (n >= 200)
WITH cohort_stats AS (
    SELECT
        e.age_cohort,
        e.prior_inpatient_cat,
        d.discharge_disposition_group,
        e.insulin_status,
        COUNT(*) AS encounter_count,
        COUNT(DISTINCT e.patient_nbr) AS unique_patients,
        SUM(e.readmitted_30d) AS readmissions_30d,
        ROUND(100.0 * SUM(e.readmitted_30d) / NULLIF(COUNT(*), 0), 2) AS readmission_rate_30d_pct
    FROM encounters e
    JOIN dim_discharge_disposition d
        ON e.discharge_disposition_id = d.discharge_disposition_id
    GROUP BY
        e.age_cohort,
        e.prior_inpatient_cat,
        d.discharge_disposition_group,
        e.insulin_status
    HAVING COUNT(*) >= 200
),
ranked_cohorts AS (
    SELECT
        *,
        RANK() OVER (ORDER BY readmission_rate_30d_pct DESC) AS risk_rank
    FROM cohort_stats
)
SELECT
    risk_rank,
    age_cohort,
    prior_inpatient_cat,
    discharge_disposition_group,
    insulin_status,
    encounter_count,
    unique_patients,
    readmissions_30d,
    readmission_rate_30d_pct
FROM ranked_cohorts
WHERE risk_rank <= 15
ORDER BY risk_rank;
