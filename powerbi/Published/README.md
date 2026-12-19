# Hospital readmissions | Power BI

Author: Chitrang

Open [Readmissions.pbix](Readmissions.pbix) in Power BI Desktop. The data snapshot is embedded. No refresh or sign-in is required to explore it locally.

Diabetes encounters   /   1999–2008   /   Early = readmitted in under 30 days. Rates are per encounter, not per patient.

- **Executive Summary**: filter the four cards and two charts using the three dropdowns. Select a chart mark to cross-filter.
- **Deep Dive**: compare the distributions and use the segment table to inspect the underlying groups.
- **Details**: filter and sort individual records. Filters are local to each page.

## Validation

Saved with Power BI Desktop and reopened as a PBIX. Checked all three page views, the embedded model, and 12 DAX measures against independent aggregations of the analysis records, overall and in each of 4 dimension filters. Filter definitions, DAX queries and expected results are in [checks.json](checks.json). Displayed values can be rounded.

SHA-256: `b436d80c1623e4bdb5b62392a15650bca23ca7cf016079a0b27db59534d4307e`

## Measures and full-sample values

- **Early rate**: `AVERAGE(Activity[Early flag])` — 0.111599
- **Encounters**: `COUNTROWS(Activity)` — 101,766
- **Early returns**: `SUM(Activity[Early flag])` — 11,357
- **Mean stay in days**: `AVERAGE(Activity[Days])` — 4.395987
- **Patients**: `DISTINCTCOUNT(Activity[Patient code])` — 71,518
- **Mean diagnoses**: `AVERAGE(Activity[Diagnoses])` — 7.422607
- **Bed days**: `SUM(Activity[Days])` — 447,362
- **Median stay**: `MEDIAN(Activity[Days])` — 4
- **Encounters per patient**: `DIVIDE([Encounters], [Patients])` — 1.422942
- **Mean prior admissions**: `AVERAGE(Activity[Prior admissions])` — 0.635566
- **Mean prior emergency visits**: `AVERAGE(Activity[Emergency visits])` — 0.197836
- **Longest stay**: `MAX(Activity[Days])` — 14

## Editable project

The [Readmissions.pbip](Readmissions.pbip) here is the source for this report. The original scaffold one directory up is separate. The csv folder is a snapshot. To refresh on another computer, update the local File.Contents paths in Power Query or the source TMDL tables to that folder, then use Home → Refresh. Rebuilding the repository's original analysis does not overwrite this release.
