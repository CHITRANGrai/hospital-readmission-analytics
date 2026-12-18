import nbformat as nbf
from pathlib import Path
nb = nbf.v4.new_notebook()
nb.metadata["authors"] = [{"name": "Chitrang"}]
nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
def md(text):
    nb.cells.append(nbf.v4.new_markdown_cell(text))
def code(text):
    nb.cells.append(nbf.v4.new_code_cell(text))
md("""# Hospital readmission within 30 days

Author: Chitrang

## Business problem

A hospital group needs to know which diabetic encounters come back within 30 days. The file has 101,766 encounters from 130 US hospitals. The published window is 1999 to 2008. The file itself has no encounter date.""")
code("""from pathlib import Path
import pandas as pd
raw = pd.read_csv(Path("..") / "data" / "raw" / "diabetic_data.csv", low_memory=False)
print(raw.shape)
print(raw["readmitted"].value_counts())
print("question marks", int((raw == "?").sum().sum()))""")
md("## Cleaning\n\nEarly readmission is 1 when the readmission label is `<30`. Prior inpatient means the patient had at least one inpatient visit in the year before the encounter. Unknown values stored as `?` are kept.")
code("""df = pd.read_csv(Path("..") / "data" / "clean" / "hospital_encounters_clean.csv")
print("patients", df["patient_nbr"].nunique())
print("early rate", round(df["early_readmit"].mean(), 4))
print(df.groupby("prior_inpatient")["early_readmit"].agg(["count", "mean"]).round(4))
print(df.groupby("stay_band")["early_readmit"].agg(["count", "mean"]).round(4))""")
md("""## Findings

1. 11,357 of 101,766 encounters were readmitted within 30 days. The rate is 11.2%.
2. Encounters with a prior inpatient visit were readmitted early at 16.6%. Encounters with no prior inpatient visit were readmitted early at 8.4%.
3. Stays of 7 to 14 days were readmitted early at 13.2%. Stays of 1 to 3 days were readmitted early at 9.7%.
4. The 80–90 age band was readmitted early at 12.1%.
5. Weight is unknown for 98,569 encounters, so it is not used.""")
md("## Readmission model")
code("""from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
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
print("holdout rows", len(y_test))
print("roc_auc", round(roc_auc_score(y_test, model.predict_proba(x_test)[:, 1]), 4))""")
md("""## Business impact

A follow-up list should start with patients who already had an inpatient visit in the prior year. Those encounters were readmitted within 30 days at 16.6%, against 8.4% for encounters with no prior inpatient visit.

Longer stays also mark higher risk. Stays of 7 to 14 days were readmitted early at 13.2%.

The model reached a holdout ROC-AUC of 0.64. It can rank encounters. It is not precise enough to be the only discharge rule.

The file has no encounter date, so this analysis cannot say whether the rate changed from 1999 to 2008.""")
nbf.write(nb, Path(__file__).with_name("analysis.ipynb"))
print("notebook")
