"""Feature engineering. web/scorer.js mirrors this file; `npm test` checks they agree."""
import re

import pandas as pd

COLUMNS = [
    "Type", "Name", "Age", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3",
    "MaturitySize", "FurLength", "Vaccinated", "Dewormed", "Sterilized", "Health",
    "Quantity", "Fee", "State", "RescuerID", "VideoAmt", "Description", "PetID",
    "PhotoAmt", "AdoptionSpeed",
]
# Fields a profile carries. RescuerID and PetID are deliberately absent.
NUMERIC_FIELDS = [
    "Type", "Age", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3",
    "MaturitySize", "FurLength", "Vaccinated", "Dewormed", "Sterilized", "Health",
    "Quantity", "Fee", "State", "VideoAmt", "PhotoAmt",
]
TEXT_FIELDS = ["Name", "Description"]
FEATURES = NUMERIC_FIELDS + ["is_mixed", "has_name", "description_length", "description_words"]
# What a lister can make worse on purpose. The sponsor feed ignores these, so stripping a
# listing of photos or text can never move an animal up the queue for donations.
LISTER_CONTROLLED = [
    "Fee", "PhotoAmt", "VideoAmt", "Vaccinated", "Dewormed", "Sterilized",
    "has_name", "description_length", "description_words",
]
FEED_FEATURES = [f for f in FEATURES if f not in LISTER_CONTROLLED]
# Code-valued columns, one-hot encoded by the logistic-regression baseline.
CATEGORICAL = [
    "Type", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3", "MaturitySize",
    "FurLength", "Vaccinated", "Dewormed", "Sterilized", "Health", "State",
]
MIXED_BREED = 307

_SPACE = " \t\n\r\f\v"
_NO_NAME = re.compile(r"no[ \t-]?name|unnamed|not (yet )?named|^none$", re.IGNORECASE | re.ASCII)


def clean_text(value):
    return value.strip(_SPACE) if isinstance(value, str) else ""


def word_count(text):
    return len([w for w in re.split("[" + _SPACE + "]+", text) if w])


def featurize(df):
    out = pd.DataFrame(index=df.index)
    for column in NUMERIC_FIELDS:
        out[column] = pd.to_numeric(df[column], errors="coerce").fillna(0).astype(float)
    names = df["Name"].map(clean_text)
    descriptions = df["Description"].map(clean_text)
    out["is_mixed"] = ((out["Breed1"] == MIXED_BREED) | (out["Breed2"] != 0)).astype(float)
    out["has_name"] = names.map(lambda n: float(bool(n) and not _NO_NAME.search(n)))
    out["description_length"] = descriptions.map(len).astype(float)
    out["description_words"] = descriptions.map(word_count).astype(float)
    return out[FEATURES]


def profiles(df):
    """Rows as plain dicts in the shape the browser uses."""
    records = []
    for row in df.to_dict("records"):
        record = {f: int(row[f]) if pd.notna(row[f]) else 0 for f in NUMERIC_FIELDS}
        record.update({f: clean_text(row[f]) for f in TEXT_FIELDS})
        records.append(record)
    return records
