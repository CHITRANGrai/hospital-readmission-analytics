# Data dictionary

Rows: 101,766
Date range: the published collection covers hospital encounters from 1999 to 2008. This file has no encounter date, so year-over-year change cannot be calculated.
Missing values: blank cells are zero. The source uses ? for unknown race, weight, payer code and medical specialty.

| Column | Meaning | Blank cells | Question marks |
|---|---|---:|---:|
| encounter_id | Encounter identifier. | 0 | 0 |
| patient_nbr | Patient identifier. | 0 | 0 |
| race | Patient race. ? means unknown. | 0 | 0 |
| gender | Patient gender. | 0 | 0 |
| age | Age band. | 0 | 0 |
| admission_type_id | Admission type code. | 0 | 0 |
| time_in_hospital | Length of stay in days. | 0 | 0 |
| num_lab_procedures | Number of lab procedures. | 0 | 0 |
| num_medications | Number of medications. | 0 | 0 |
| number_outpatient | Outpatient visits in the year before this encounter. | 0 | 0 |
| number_emergency | Emergency visits in the year before this encounter. | 0 | 0 |
| number_inpatient | Inpatient visits in the year before this encounter. | 0 | 0 |
| number_diagnoses | Number of diagnoses. | 0 | 0 |
| diabetesMed | Whether a diabetes medication was prescribed. | 0 | 0 |
| readmitted | Readmission label: <30, >30, or NO. | 0 | 0 |
| early_readmit | 1 if readmitted is <30. | 0 | 0 |
| prior_inpatient | prior inpatient when number_inpatient is above zero. | 0 | 0 |
| stay_band | Length-of-stay band. | 0 | 0 |
