# Power BI build guide

Author: Chitrang

This package is generated and NOT verified. Open `HospitalReadmission.pbip` in Power BI Desktop and save a `.pbix` yourself. No `.pbix` file is included.

dim_date lists the published collection years 1999 to 2008. The encounter file has no date, so do not join it to dim_date and do not calculate year-over-year change from it.

## Relationships

- fact_encounters[age] to dim_age[age]
- fact_encounters[stay_band] to dim_stay[stay_band]
- fact_encounters[prior_inpatient] to dim_prior[prior_inpatient]

## Executive Summary

Cards: Encounters, Early Readmissions, Early Readmission Rate, Rate Gap. Bar chart of age and early readmission rate. Slicers: age, stay band, prior inpatient.

## Deep Dive

Matrix of age and stay band with encounters, early readmissions and rate. Column chart of prior inpatient and rate.

## Details

Table of encounter_id, age, gender, time_in_hospital, number_inpatient, diabetesMed, readmitted.
