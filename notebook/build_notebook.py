"""Write notebook/long_wait_fund.ipynb from the pipeline source, so the two cannot drift apart.

`--check CSV` also runs every code cell against that file, in a temporary folder.
"""
import argparse
import json
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebook" / "long_wait_fund.ipynb"

FIND_DATA = '''import os
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

if os.environ.get("LWF_DATA"):
    DATA = Path(os.environ["LWF_DATA"])
else:
    here = "petfinder-ai-fur-good/petfinder-adoption-prediction/train/train.csv"
    found = [p for p in (Path("/kaggle/input/competitions") / here, Path("/kaggle/input") / here) if p.exists()]
    assert found, "Attach the hackathon data to this notebook"
    DATA = found[0]
print(DATA)'''

TRAIN = '''import train
from features import FEATURES, featurize

df = train.load(DATA)
if train.is_placeholder(df, DATA):
    print("PLACEHOLDER: synthetic data. Every number and chart below is meaningless.")
report = train.main(["--data", str(DATA), "--web-dir", "web", "--reports-dir", "reports"])'''

LOOK = '''fig, axes = plt.subplots(1, 2, figsize=(11, 3.5))
share = df["AdoptionSpeed"].value_counts(normalize=True).sort_index()
axes[0].bar(share.index, share.values)
axes[0].set(title="Listings by adoption speed", xlabel="AdoptionSpeed (4 = 100+ days)", ylabel="Share")
photos = df["PhotoAmt"].clip(upper=10).astype(int)
wait = df["AdoptionSpeed"].eq(4).groupby(photos).mean()
axes[1].plot(wait.index, wait.values, marker="o")
axes[1].set(title="Waiting 100+ days, by photo count", xlabel="Photos (10 = 10 or more)", ylabel="Share", ylim=(0, 1))
plt.tight_layout(); plt.show()'''

ERRORS = '''x, y = featurize(df), df["AdoptionSpeed"].to_numpy().astype(int)
groups = df["RescuerID"].astype(str).to_numpy()
proba, label, _ = train.cross_validate(x, y, groups, train.fit_lgbm, 300, 42)
waits, chance = (y == 4).astype(int), proba[:, 4]

bins = report["models"]["lightgbm"]["calibration_waits_100_days"]["bins"]
plt.figure(figsize=(4.5, 4))
plt.plot([0, 1], [0, 1], "--", color="gray")
plt.plot([b["mean_predicted"] for b in bins], [b["observed_rate"] for b in bins], marker="o")
plt.xlabel("Predicted chance of 100+ days"); plt.ylabel("Observed share"); plt.title("Calibration (held-out folds)")
plt.show()

from sklearn.metrics import roc_auc_score
age_band = pd.cut(df["Age"], [-1, 3, 12, 48, 1000], labels=["0-3 months", "4-12 months", "1-4 years", "over 4 years"])
rows = []
for name, mask in ([("Dogs", df["Type"] == 1), ("Cats", df["Type"] == 2)]
                   + [(str(b), age_band == b) for b in age_band.cat.categories]):
    m = mask.to_numpy()
    if m.sum() < 30 or len(set(waits[m])) < 2:
        continue
    rows.append({"Group": name, "Listings": int(m.sum()), "AUC 100+": roc_auc_score(waits[m], chance[m]),
                 "Predicted": chance[m].mean(), "Observed": waits[m].mean()})
print(pd.DataFrame(rows).round(3).to_string(index=False))
print()
print(pd.crosstab(pd.Series(y, name="Actual"), pd.Series(label, name="Predicted")).to_string())'''

RANKING = '''order = np.argsort(-chance)
rng = np.random.default_rng(0)
rows = []
for size in (0.05, 0.10, 0.20):
    n = int(len(y) * size)
    draws = [waits[order[:n]][rng.integers(0, n, n)].mean() for _ in range(1000)]
    low, high = np.quantile(draws, [0.025, 0.975])
    rows.append({"Feed shows top": f"{size:.0%}", "Really waited 100+": waits[order[:n]].mean(),
                 "95% low": low, "95% high": high, "Random feed": waits.mean()})
print(pd.DataFrame(rows).round(3).to_string(index=False))'''


def cells():
    md = lambda text: ("markdown", text)
    code = lambda text: ("code", text)
    source = lambda name: code(f"%%writefile {name}\n" + (ROOT / "pipeline" / name).read_text(encoding="utf-8").rstrip())
    return [
        md("# Long-Wait Fund: which animals will wait longest?\n\nA sponsor feed only helps if it points donors "
           "at the animals that really wait. This notebook trains that ranking model, checks it on rescuers it "
           "has never seen, and exports it to the JSON file the live site runs in the browser."),
        code(FIND_DATA),
        md("## The pipeline\n\nThe next four cells are the project's own source files, unchanged. The synthetic generator is "
           "here because the site's demo animals are invented: no contest data is published."),
        source("features.py"), source("export.py"), source("make_placeholder_data.py"), source("train.py"),
        md("## Train and compare with baselines\n\nFolds are grouped by rescuer. One rescuer often lists many "
           "similar animals, so splitting them across train and test would make the scores look better than they are."),
        code(TRAIN),
        md("## The data"), code(LOOK),
        md("## Where the model is right and wrong\n\nCare costs are shown to donors, so the probabilities have "
           "to be calibrated, not only well ordered."),
        code(ERRORS),
        md("## Does the feed find the right animals?\n\nOf the animals at the top of the feed, how many really "
           "waited 100+ days, against a feed in random order?"),
        code(RANKING),
        md("## Limits\n\n- Adoption speed 4 means \"100 days or more\", so long waits and their costs are underestimated.\n"
           "- Photo and description effects are correlations in past listings. They do not prove that a change shortens a wait.\n"
           "- The listings come from one Malaysian site and may not carry over to other countries."),
    ]


def build():
    def cell(i, kind, text):
        base = {"cell_type": kind, "id": f"cell-{i}", "metadata": {}, "source": text.splitlines(keepends=True)}
        return base if kind == "markdown" else {**base, "execution_count": None, "outputs": []}
    book = {"cells": [cell(i, *c) for i, c in enumerate(cells())], "nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python"}}}
    OUT.write_text(json.dumps(book, indent=1), encoding="utf-8")
    print(f"Wrote {OUT}")


def check(csv):
    import sys
    os.environ["LWF_DATA"], os.environ["MPLBACKEND"] = str(Path(csv).resolve()), "Agg"
    here, space = os.getcwd(), {"__name__": "__main__"}
    with tempfile.TemporaryDirectory() as folder:
        os.chdir(folder)
        sys.path.insert(0, folder)
        try:
            for kind, text in cells():
                if text.startswith("%%writefile "):
                    head, body = text.split("\n", 1)
                    Path(head.split()[1]).write_text(body, encoding="utf-8")
                elif kind == "code":
                    exec(compile(text, "cell", "exec"), space)
        finally:
            os.chdir(here)
    print("Every code cell ran.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", metavar="CSV")
    args = parser.parse_args()
    build()
    if args.check:
        check(args.check)
