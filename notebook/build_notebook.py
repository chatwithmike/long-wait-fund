"""Write notebook/overlooked.ipynb from the pipeline source, so the two cannot drift apart.

`--check CSV` also runs every code cell against that file, in a temporary folder.
"""
import argparse
import json
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebook" / "overlooked.ipynb"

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
proba, label, _ = train.cross_validate(x, y, groups, train.fit_feed, 300, 42)
waits, chance = (y == 4).astype(int), proba[:, 4]

bins = report["models"]["lightgbm_feed"]["calibration_waits_100_days"]["bins"]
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

GAMING = '''from features import FEED_FEATURES

emptied = x.assign(PhotoAmt=0, VideoAmt=0, has_name=0, description_length=0, description_words=0)
rows, honest_scores = [], {}
for name, columns in [("Every listing fact", FEATURES), ("Sponsor feed model", FEED_FEATURES)]:
    honest, cheating = np.zeros(len(y)), np.zeros(len(y))
    for a, b in train.split(y, groups, 5, 42):
        model = train.train_lgbm(x.iloc[a][columns], y[a], 300, 42)
        honest[b] = model.predict(x.iloc[b][columns])[:, 4]
        cheating[b] = model.predict(emptied.iloc[b][columns])[:, 4]
    line = np.sort(honest)[-int(len(y) * 0.10)]
    outside = honest < line
    honest_scores[name] = honest
    rows.append({"Ranking model": name, "Mean chance, honest": honest.mean(), "Mean chance, emptied": cheating.mean(),
                 "Cheats reaching top 10%": (cheating[outside] >= line).mean()})
print(pd.DataFrame(rows).round(3).to_string(index=False))'''

RANKING = '''rng = np.random.default_rng(0)
rows = []
for size in (0.05, 0.10, 0.20):
    n = int(len(y) * size)
    for name, scores in honest_scores.items():
        top = waits[np.argsort(-scores)[:n]]
        draws = [top[rng.integers(0, n, n)].mean() for _ in range(1000)]
        low, high = np.quantile(draws, [0.025, 0.975])
        rows.append({"Ranking model": name, "Feed shows top": f"{size:.0%}", "Really waited 100+": top.mean(),
                     "95% low": low, "95% high": high, "Random feed": waits.mean()})
print(pd.DataFrame(rows).round(3).to_string(index=False))'''


PHOTOS = '''import photos

folder = DATA.parent.parent / "train_images"
if folder.exists():
    vectors = photos.embed([folder / f"{p}-1.jpg" for p in df["PetID"]])
    scores = photos.compare(x, y, groups, vectors)
    print(pd.DataFrame([{"Model": k, "AUC 100+": roc_auc_score(waits, v),
                         "Top 10% really waited 100+": waits[np.argsort(-v)[:len(y) // 10]].mean()}
                        for k, v in scores.items()]).round(3).to_string(index=False))
    for name in ("All facts", "Feed facts"):
        print(name, "- AUC gained from the photo: %.3f (95%% interval %.3f to %.3f)"
              % photos.gain(waits, groups, scores[name + " + photo"], scores[name]))
    print("Listings outside the top 10%% that get in by swapping their photo: %.0f%%" % (100 * photos.swap_test(x, y, groups, vectors)))
else:
    vectors = None
    print("The contest photos are not attached, so this section is skipped.")'''

GAME = '''import make_game

photo_side = np.where(df["PhotoAmt"] > 0, 400, 0)  # the site build also checks each photo's real size
rounds, accuracy = make_game.rounds(df, photo_side, 130, vectors)
accuracy["Animal"] = accuracy["Type"].map({1: "Dogs", 2: "Cats"})
accuracy["Age"] = accuracy["band"].map(dict(enumerate(["0-3 months", "4-12 months", "1-4 years", "over 4 years"])))
print("How often the AI picks the pet that waited (a coin would get 0.5):")
print(accuracy.pivot_table(index="Animal", columns="Age", values="ai_right").round(2).to_string())
print("Average: %.2f, or about %.1f of 5 rounds" % (accuracy["ai_right"].mean(), 5 * accuracy["ai_right"].mean()))
print()
print("What the game teaches (share still waiting after 100 days):")
print(pd.DataFrame([{"Fact": k, "First group": v["a"]["share"], "n": v["a"]["n"], "Second group": v["b"]["share"], "n ": v["b"]["n"]}
                    for k, v in make_game.lessons(df).items()]).to_string(index=False))'''

PLAYS = '''import plays

print(plays.play_check_table().to_string(index=False))'''

INCOME = '''rows = []
for month in (1, 12):
    total, drivers = plays.income_range(month)
    low, middle, high = np.quantile(total, [0.1, 0.5, 0.9])
    rows.append({"Month": month, "Low (10%)": low, "Middle": middle, "High (90%)": high})
print("RM reaching animals in one month, per 1,000 monthly users, after card fees")
print(pd.DataFrame(rows).round(0).astype(int).to_string(index=False))
print()
print("What matters most (rank correlation with the month-12 total):")
print(pd.Series(drivers).sort_values(ascending=False).round(2).to_string())'''


def cells():
    md = lambda text: ("markdown", text)
    code = lambda text: ("code", text)
    source = lambda name: code(f"%%writefile {name}\n" + (ROOT / "pipeline" / name).read_text(encoding="utf-8").rstrip())
    return [
        md("# Overlooked: the daily game that funds waiting pets\n\nPlayers see two real pets and guess which one was still "
           "waiting after 100 days. They play against an AI, then meet the pets it expects to wait longest now. This notebook trains "
           "that AI, checks it on rescuers it has never seen, tests whether it can be cheated, builds the game's rounds and estimates the income."),
        code(FIND_DATA),
        md("## The pipeline\n\nThe next cells are the project's own source files, unchanged. The synthetic generator only makes rows for "
           "automated tests."),
        source("features.py"), source("export.py"), source("make_placeholder_data.py"), source("train.py"),
        source("photos.py"), source("make_game.py"), source("plays.py"),
        md("## Train and compare with baselines\n\nFolds are grouped by rescuer. One rescuer often lists many "
           "similar animals, so splitting them across train and test would make the scores look better than they are."),
        code(TRAIN),
        md("## The data"), code(LOOK),
        md("## Where the sponsor feed is right and wrong\n\nThese charts use the feed's own model (see the next section). Care costs are shown to donors, so the probabilities have "
           "to be calibrated, not only well ordered."),
        code(ERRORS),
        md("## Can a lister cheat?\n\nLong waits earn sponsorship, so a dishonest lister could post a worse listing on purpose. "
           "Here every listing loses its photos, videos, name and description. With a model that uses every fact, that pays. "
           "The sponsor feed uses a second model that never sees anything a lister can make worse, so it gains nothing."),
        code(GAMING),
        md("## Does the feed find the right animals?\n\nOf the animals at the top of the feed, how many really "
           "waited 100+ days, against a feed in random order?"),
        code(RANKING),
        md("## Do photos help?\n\nPhoto features come from a small pretrained network, squeezed to 24 numbers inside each training fold. "
           "The gain is measured on held-out rescuers. A photo helps, but a lister chooses it, so the last line tests what happens if a lister "
           "swaps in another pet's photo. That is why the photo informs the game's AI, where no money is at stake, and not the sponsor ranking."),
        code(PHOTOS),
        md("## The game\n\nEach round pairs two pets of the same species and age band: one adopted within 30 days, one still waiting after 100. "
           "The AI sees the photo and the cheat-resistant facts, much as a player does. Its pick comes from a fold model that saw neither pet, and rounds are drawn without checking whether it was right."),
        code(GAME),
        md("## Can bots drain the sponsor?\n\n**Simulated players, not real ones.** Timing rules stop simple bots and miss one that copies people. "
           "So the money rules do the real work: one counted game a day per signed-in player, a pledge with a fixed total, and money that always goes to "
           "the next pet in line. A cheat can release the pledge sooner but cannot raise it or point it at a chosen animal."),
        code(PLAYS),
        md("## What could it raise?\n\n**An estimate from assumptions, not a measurement.** Every input varies at once. The top giving rate, 1.6% of visitors, and "
           "the range for keeping monthly donors come from M+R Benchmarks 2026 (71% after a year), mostly large US charities. "
           "Half the draws have no game sponsor at all."),
        code(INCOME),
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
