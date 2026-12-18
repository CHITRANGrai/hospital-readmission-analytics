"""Clean the UCI diabetes hospital file and write the portfolio artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "diabetic_data.csv"
INK = "12355B"


def load() -> pd.DataFrame:
    df = pd.read_csv(RAW, low_memory=False)
    df["early_readmit"] = (df["readmitted"] == "<30").astype(int)
    df["prior_inpatient"] = (df["number_inpatient"] > 0).map({True: "prior inpatient", False: "no prior inpatient"})
    df["stay_band"] = pd.cut(df["time_in_hospital"], bins=[0, 3, 6, 14], labels=["1-3 days", "4-6 days", "7-14 days"]).astype(str)
    return df


def rate(frame: pd.DataFrame) -> float:
    return float(frame["early_readmit"].mean()) if len(frame) else 0.0


def insights(df: pd.DataFrame) -> dict:
    num = ["time_in_hospital", "num_lab_procedures", "num_medications", "number_outpatient", "number_emergency", "number_inpatient", "number_diagnoses"]
    cat = ["age", "gender", "diabetesMed"]
    x = df[num + cat]
    y = df["early_readmit"]
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.25, random_state=42, stratify=y)
    model = Pipeline([
        ("prep", ColumnTransformer([("num", StandardScaler(), num), ("cat", OneHotEncoder(handle_unknown="ignore"), cat)])),
        ("clf", LogisticRegression(max_iter=400, class_weight="balanced")),
    ])
    model.fit(x_train, y_train)
    return {
        "rows": int(len(df)),
        "patients": int(df["patient_nbr"].nunique()),
        "early": int(df["early_readmit"].sum()),
        "early_rate": rate(df),
        "prior_rate": rate(df[df["prior_inpatient"] == "prior inpatient"]),
        "prior_rows": int((df["prior_inpatient"] == "prior inpatient").sum()),
        "none_rate": rate(df[df["prior_inpatient"] == "no prior inpatient"]),
        "none_rows": int((df["prior_inpatient"] == "no prior inpatient").sum()),
        "long_rate": rate(df[df["stay_band"] == "7-14 days"]),
        "short_rate": rate(df[df["stay_band"] == "1-3 days"]),
        "med_rate": rate(df[df["diabetesMed"] == "Yes"]),
        "nomed_rate": rate(df[df["diabetesMed"] == "No"]),
        "older_rate": rate(df[df["age"] == "[80-90)"]),
        "model_auc": float(roc_auc_score(y_test, model.predict_proba(x_test)[:, 1])),
        "model_holdout_rows": int(len(y_test)),
        "question_marks": {col: int((df[col] == "?").sum()) for col in ["race", "weight", "payer_code", "medical_specialty"] if col in df},
    }


def write_dictionary(df: pd.DataFrame) -> None:
    keep = ["encounter_id", "patient_nbr", "race", "gender", "age", "admission_type_id", "time_in_hospital", "num_lab_procedures", "num_medications", "number_outpatient", "number_emergency", "number_inpatient", "number_diagnoses", "diabetesMed", "readmitted", "early_readmit", "prior_inpatient", "stay_band"]
    lines = [
        "# Data dictionary",
        "",
        f"Rows: {len(df):,}",
        "Date range: the published collection covers hospital encounters from 1999 to 2008. This file has no encounter date, so year-over-year change cannot be calculated.",
        "Missing values: blank cells are zero. The source uses ? for unknown race, weight, payer code and medical specialty.",
        "",
        "| Column | Meaning | Blank cells | Question marks |",
        "|---|---|---:|---:|",
    ]
    meanings = {
        "encounter_id": "Encounter identifier.",
        "patient_nbr": "Patient identifier.",
        "race": "Patient race. ? means unknown.",
        "gender": "Patient gender.",
        "age": "Age band.",
        "admission_type_id": "Admission type code.",
        "time_in_hospital": "Length of stay in days.",
        "num_lab_procedures": "Number of lab procedures.",
        "num_medications": "Number of medications.",
        "number_outpatient": "Outpatient visits in the year before this encounter.",
        "number_emergency": "Emergency visits in the year before this encounter.",
        "number_inpatient": "Inpatient visits in the year before this encounter.",
        "number_diagnoses": "Number of diagnoses.",
        "diabetesMed": "Whether a diabetes medication was prescribed.",
        "readmitted": "Readmission label: <30, >30, or NO.",
        "early_readmit": "1 if readmitted is <30.",
        "prior_inpatient": "prior inpatient when number_inpatient is above zero.",
        "stay_band": "Length-of-stay band.",
    }
    for col in keep:
        marks = int((df[col] == "?").sum()) if df[col].dtype == object else 0
        lines.append(f"| {col} | {meanings[col]} | {int(df[col].isna().sum())} | {marks} |")
    (ROOT / "docs" / "data_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def style_header(ws, cols):
    for col in range(1, cols + 1):
        cell = ws.cell(1, col)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=INK)
        cell.alignment = Alignment(vertical="center")


def write_excel(raw: pd.DataFrame, df: pd.DataFrame) -> None:
    wb = Workbook()
    wb.properties.creator = "Chitrang"
    wb.properties.lastModifiedBy = "Chitrang"
    wb.properties.title = "Hospital readmission analytics"
    cover = wb.active
    cover.title = "Cover"
    cover["A1"] = "Hospital readmission within 30 days"
    cover["A1"].font = Font(name="Calibri", size=22, bold=True, color=INK)
    cover["A3"] = "Author: Chitrang"
    cover["A4"] = "Age, stay and prior-inpatient dropdowns filter the KPI formulas."
    cover["A5"] = "Pivot tables and slicers are not created by this workbook. Add them in Excel if you want them."
    cover["A6"] = "The source file has no encounter date. The comparison is prior inpatient visits versus none."
    cover.column_dimensions["A"].width = 96
    raw_keep = ["encounter_id", "patient_nbr", "race", "gender", "age", "time_in_hospital", "number_inpatient", "number_emergency", "number_diagnoses", "diabetesMed", "readmitted"]
    raw_ws = wb.create_sheet("Raw Data")
    raw_view = raw[raw_keep]
    for row in dataframe_to_rows(raw_view, index=False, header=True):
        raw_ws.append(row)
    style_header(raw_ws, len(raw_keep))
    raw_ws.add_table(Table(displayName="RawEncounters", ref=f"A1:{get_column_letter(len(raw_keep))}{len(raw_view)+1}", tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)))
    cols = raw_keep + ["prior_inpatient", "stay_band", "early_readmit"]
    clean = df[cols]
    clean_ws = wb.create_sheet("Cleaned Data")
    for row in dataframe_to_rows(clean.drop(columns=["early_readmit"]), index=False, header=True):
        clean_ws.append(row)
    clean_ws.cell(1, 14, "early_readmit")
    style_header(clean_ws, 14)
    for i in range(2, len(clean) + 2):
        clean_ws.cell(i, 14, f'=IF(K{i}="<30",1,0)')
    clean_ws.add_table(Table(displayName="CleanEncounters", ref=f"A1:N{len(clean)+1}", tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)))
    dict_ws = wb.create_sheet("Data Dictionary")
    dict_ws.append(["Column", "Meaning"])
    style_header(dict_ws, 2)
    for col in cols:
        dict_ws.append([col, col.replace("_", " ")])
    lists = wb.create_sheet("Lists")
    ages = ["All"] + sorted(df["age"].unique())
    stays = ["All", "1-3 days", "4-6 days", "7-14 days"]
    priors = ["All", "prior inpatient", "no prior inpatient"]
    for i, value in enumerate(ages, start=2):
        lists.cell(i, 1, value)
    for i, value in enumerate(stays, start=2):
        lists.cell(i, 2, value)
    for i, value in enumerate(priors, start=2):
        lists.cell(i, 3, value)
    lists.sheet_state = "hidden"
    calc = wb.create_sheet("Calculations")
    age = 'IF(Dashboard!$B$2="All",CleanEncounters[age],Dashboard!$B$2)'
    stay = 'IF(Dashboard!$B$3="All",CleanEncounters[stay_band],Dashboard!$B$3)'
    prior = 'IF(Dashboard!$B$4="All",CleanEncounters[prior_inpatient],Dashboard!$B$4)'
    match = f"(CleanEncounters[age]={age})*(CleanEncounters[stay_band]={stay})*(CleanEncounters[prior_inpatient]={prior})"
    calc["A5"] = "Encounters"
    calc["B5"] = f"=SUMPRODUCT({match})"
    calc["A6"] = "Early readmissions"
    calc["B6"] = f"=SUMPRODUCT((CleanEncounters[early_readmit])*{match})"
    calc["A7"] = "Early readmission rate"
    calc["B7"] = "=IF(B5=0,NA(),B6/B5)"
    calc["B7"].number_format = "0.0%"
    calc["A9"] = "Age"
    calc["B9"] = "Encounters"
    calc["C9"] = "Early readmissions"
    calc["D9"] = "Rate"
    for i, age_label in enumerate(sorted(df["age"].unique()), start=10):
        calc.cell(i, 1, age_label)
        calc.cell(i, 2, f'=SUMPRODUCT((CleanEncounters[age]=A{i})*(CleanEncounters[stay_band]=IF(Dashboard!$B$3="All",CleanEncounters[stay_band],Dashboard!$B$3))*(CleanEncounters[prior_inpatient]=IF(Dashboard!$B$4="All",CleanEncounters[prior_inpatient],Dashboard!$B$4)))')
        calc.cell(i, 3, f'=SUMPRODUCT((CleanEncounters[early_readmit])*(CleanEncounters[age]=A{i})*(CleanEncounters[stay_band]=IF(Dashboard!$B$3="All",CleanEncounters[stay_band],Dashboard!$B$3))*(CleanEncounters[prior_inpatient]=IF(Dashboard!$B$4="All",CleanEncounters[prior_inpatient],Dashboard!$B$4)))')
        calc.cell(i, 4, f"=IF(B{i}=0,NA(),C{i}/B{i})")
        calc.cell(i, 4).number_format = "0.0%"
    dash = wb.create_sheet("Dashboard", 1)
    dash["A1"] = "Readmission within 30 days"
    dash["A1"].font = Font(name="Calibri", size=20, bold=True, color=INK)
    dash["A2"] = "Age"
    dash["B2"] = "All"
    dash["A3"] = "Stay"
    dash["B3"] = "All"
    dash["A4"] = "Prior inpatient"
    dash["B4"] = "All"
    dash["A6"] = "Early readmission rate"
    dash["B6"] = "=Calculations!B7"
    dash["B6"].number_format = "0.0%"
    dash["B6"].font = Font(name="Calibri", size=16, bold=True)
    age_dv = DataValidation(type="list", formula1=f"=Lists!$A$2:$A${1+len(ages)}", allow_blank=False)
    stay_dv = DataValidation(type="list", formula1="=Lists!$B$2:$B$5", allow_blank=False)
    prior_dv = DataValidation(type="list", formula1="=Lists!$C$2:$C$4", allow_blank=False)
    dash.add_data_validation(age_dv)
    dash.add_data_validation(stay_dv)
    dash.add_data_validation(prior_dv)
    age_dv.add(dash["B2"])
    stay_dv.add(dash["B3"])
    prior_dv.add(dash["B4"])
    dash["A8"] = "Early readmission by age"
    for i in range(10):
        dash.cell(9 + i, 1, f"=Calculations!A{10+i}")
        dash.cell(9 + i, 2, f"=Calculations!D{10+i}")
        dash.cell(9 + i, 2).number_format = "0.0%"
    chart = BarChart()
    chart.title = "Early readmission by age"
    data = Reference(dash, min_col=2, min_row=8, max_row=18)
    cats = Reference(dash, min_col=1, min_row=9, max_row=18)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.style = 10
    dash.add_chart(chart, "D8")
    dash.conditional_formatting.add("B9:B18", ColorScaleRule(start_type="min", start_color="E7EEF6", mid_type="percentile", mid_value=50, mid_color="F4D6D2", end_type="max", end_color="C4493A"))
    dash["A21"] = "Built by Chitrang"
    dash.column_dimensions["A"].width = 28
    dash.sheet_view.showGridLines = False
    wb.save(ROOT / "excel" / "hospital-readmission-analytics.xlsx")


def write_powerbi(df: pd.DataFrame) -> None:
    csv_dir = ROOT / "powerbi" / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)
    keep = ["encounter_id", "patient_nbr", "age", "gender", "race", "time_in_hospital", "number_inpatient", "number_emergency", "number_diagnoses", "diabetesMed", "readmitted", "early_readmit", "prior_inpatient", "stay_band"]
    df[keep].to_csv(csv_dir / "fact_encounters.csv", index=False)
    for name, column, key in (("dim_age", "age", "age_key"), ("dim_stay", "stay_band", "stay_key"), ("dim_prior", "prior_inpatient", "prior_key")):
        dim = pd.DataFrame({column: sorted(df[column].unique())})
        dim.insert(0, key, range(1, len(dim) + 1))
        dim.to_csv(csv_dir / f"{name}.csv", index=False)
    pd.DataFrame({"year": list(range(1999, 2009)), "year_label": [str(year) for year in range(1999, 2009)]}).to_csv(csv_dir / "dim_date.csv", index=False)
    (ROOT / "powerbi" / "measures.dax").write_text("""# Readmission measures
# Author: Chitrang
# The source file has no encounter date. Year measures describe the published 1999-2008 window and cannot be calculated from an encounter date.

Encounters = COUNTROWS ( fact_encounters )
Patients = DISTINCTCOUNT ( fact_encounters[patient_nbr] )
Early Readmissions = SUM ( fact_encounters[early_readmit] )
Early Readmission Rate = DIVIDE ( [Early Readmissions], [Encounters] )
Prior Inpatient Encounters = CALCULATE ( [Encounters], fact_encounters[prior_inpatient] = "prior inpatient" )
No Prior Encounters = CALCULATE ( [Encounters], fact_encounters[prior_inpatient] = "no prior inpatient" )
Prior Inpatient Rate = CALCULATE ( [Early Readmission Rate], fact_encounters[prior_inpatient] = "prior inpatient" )
No Prior Rate = CALCULATE ( [Early Readmission Rate], fact_encounters[prior_inpatient] = "no prior inpatient" )
Rate Gap = [Prior Inpatient Rate] - [No Prior Rate]
Share of Early Readmissions = DIVIDE ( [Early Readmissions], CALCULATE ( [Early Readmissions], ALLSELECTED ( fact_encounters ) ) )
Age Rank = RANKX ( ALLSELECTED ( dim_age ), [Early Readmission Rate], , DESC, DENSE )
Average Stay = AVERAGE ( fact_encounters[time_in_hospital] )
Long Stay Rate = CALCULATE ( [Early Readmission Rate], fact_encounters[stay_band] = "7-14 days" )
Short Stay Rate = CALCULATE ( [Early Readmission Rate], fact_encounters[stay_band] = "1-3 days" )
Medication Rate = CALCULATE ( [Early Readmission Rate], fact_encounters[diabetesMed] = "Yes" )
""", encoding="utf-8")
    (ROOT / "powerbi" / "theme.json").write_text(json.dumps({"name": "Chitrang Hospital", "dataColors": ["#12355B", "#C4493A", "#0F6E56", "#1D4E89", "#B45309", "#5F0F40"], "background": "#F5F7FA", "foreground": "#122033", "tableAccent": "#12355B"}, indent=2), encoding="utf-8")
    (ROOT / "powerbi" / "HospitalReadmission.pbip").write_text(json.dumps({"version": "1.0", "artifacts": [{"report": {"path": "HospitalReadmission.Report"}}], "settings": {}}, indent=2), encoding="utf-8")
    report = ROOT / "powerbi" / "HospitalReadmission.Report"
    model = ROOT / "powerbi" / "HospitalReadmission.SemanticModel"
    (report / "definition" / "pages").mkdir(parents=True, exist_ok=True)
    (model / "definition" / "tables").mkdir(parents=True, exist_ok=True)
    (report / "definition.pbir").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": "../HospitalReadmission.SemanticModel"}}}, indent=2), encoding="utf-8")
    (model / "definition.pbism").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.0", "settings": {}}, indent=2), encoding="utf-8")
    (model / "definition" / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1567\n\n\tmodel Model\n\t\tculture: en-US\n\t\tdefaultPowerBIDataSourceVersion: powerBI_V3\n", encoding="utf-8")
    (model / "definition" / "model.tmdl").write_text("model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\nref table fact_encounters\nref table dim_age\nref table dim_stay\nref table dim_prior\nref table dim_date\n", encoding="utf-8")

    def table_tmdl(name, columns, csv_name):
        lines = [f"table {name}", ""]
        for col, dtype in columns:
            lines += [f"\tcolumn {col}", f"\t\tdataType: {dtype}", f"\t\tsourceColumn: {col}", ""]
        path = str(csv_dir / csv_name).replace("\\", "\\\\")
        lines += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\tlet", f'\t\t\t\tSource = Csv.Document(File.Contents("{path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),', "\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])", "\t\t\tin", "\t\t\t\tPromoted", ""]
        return "\n".join(lines)

    (model / "definition" / "tables" / "fact_encounters.tmdl").write_text(table_tmdl("fact_encounters", [("encounter_id", "int64"), ("patient_nbr", "int64"), ("age", "string"), ("gender", "string"), ("race", "string"), ("time_in_hospital", "int64"), ("number_inpatient", "int64"), ("number_emergency", "int64"), ("number_diagnoses", "int64"), ("diabetesMed", "string"), ("readmitted", "string"), ("early_readmit", "int64"), ("prior_inpatient", "string"), ("stay_band", "string")], "fact_encounters.csv") + "\n\tmeasure Encounters = COUNTROWS(fact_encounters)\n\tmeasure 'Early Readmission Rate' = DIVIDE(SUM(fact_encounters[early_readmit]), [Encounters])\n", encoding="utf-8")
    (model / "definition" / "tables" / "dim_age.tmdl").write_text(table_tmdl("dim_age", [("age_key", "int64"), ("age", "string")], "dim_age.csv"), encoding="utf-8")
    (model / "definition" / "tables" / "dim_stay.tmdl").write_text(table_tmdl("dim_stay", [("stay_key", "int64"), ("stay_band", "string")], "dim_stay.csv"), encoding="utf-8")
    (model / "definition" / "tables" / "dim_prior.tmdl").write_text(table_tmdl("dim_prior", [("prior_key", "int64"), ("prior_inpatient", "string")], "dim_prior.csv"), encoding="utf-8")
    (model / "definition" / "tables" / "dim_date.tmdl").write_text(table_tmdl("dim_date", [("year", "int64"), ("year_label", "string")], "dim_date.csv"), encoding="utf-8")
    (model / "definition" / "relationships.tmdl").write_text("relationship age\n\tfromColumn: fact_encounters.age\n\ttoColumn: dim_age.age\n\nrelationship stay\n\tfromColumn: fact_encounters.stay_band\n\ttoColumn: dim_stay.stay_band\n\nrelationship prior\n\tfromColumn: fact_encounters.prior_inpatient\n\ttoColumn: dim_prior.prior_inpatient\n", encoding="utf-8")
    pages = report / "definition" / "pages"
    (pages / "pages.json").write_text(json.dumps({"pageOrder": ["executive", "deepdive", "details"], "activePageName": "executive"}, indent=2), encoding="utf-8")
    for name, display in (("executive", "Executive Summary"), ("deepdive", "Deep Dive"), ("details", "Details")):
        page_dir = pages / name
        page_dir.mkdir(exist_ok=True)
        (page_dir / "page.json").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json", "name": name, "displayName": display, "displayOption": "FitToPage", "height": 720, "width": 1280}, indent=2), encoding="utf-8")
    (report / "definition" / "version.json").write_text(json.dumps({"version": "2.0.0"}, indent=2), encoding="utf-8")
    (report / "definition" / "report.json").write_text(json.dumps({"themeCollection": {"baseTheme": {"name": "CY24SU10"}}}, indent=2), encoding="utf-8")
    (ROOT / "powerbi" / "BUILD_GUIDE.md").write_text("""# Power BI build guide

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
""", encoding="utf-8")


def write_json(df: pd.DataFrame, info: dict) -> None:
    keep = ["encounter_id", "age", "gender", "race", "time_in_hospital", "number_inpatient", "diabetesMed", "readmitted", "early_readmit", "prior_inpatient", "stay_band"]
    payload = {"rows": df[keep].to_dict(orient="records"), "insights": {key: info[key] for key in ["rows", "patients", "early", "early_rate", "prior_rate", "none_rate", "long_rate", "short_rate", "older_rate", "model_auc"]}}
    (ROOT / "dashboard" / "data" / "encounters.json").write_text(json.dumps(payload), encoding="utf-8")


def main() -> None:
    raw = pd.read_csv(RAW, low_memory=False)
    df = load()
    df.to_csv(ROOT / "data" / "clean" / "hospital_encounters_clean.csv", index=False)
    info = insights(df)
    (ROOT / "docs" / "insights.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    write_dictionary(df)
    write_excel(raw, df)
    write_powerbi(df)
    write_json(df, info)
    print("rows", info["rows"], "early", round(info["early_rate"], 4), "auc", round(info["model_auc"], 4))


if __name__ == "__main__":
    main()
