"""Cross-validate the adoption-wait model and export it for the browser."""
import argparse
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, cohen_kappa_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from export import export_model
from features import CATEGORICAL, COLUMNS, FEATURES, FEED_FEATURES, MIXED_BREED, featurize, profiles
from make_placeholder_data import make

ROOT = Path(__file__).resolve().parents[1]
CLASSES = 5
# Assumed days in care per AdoptionSpeed class. Class 4 is "100+", so 100 is a floor.
CLASS_DAYS = [1, 4, 19, 60, 100]
DAILY_COST_USD = 0.70
PARAMS = {
    "objective": "multiclass", "num_class": CLASSES, "learning_rate": 0.02, "num_leaves": 15,
    "min_data_in_leaf": 80, "feature_fraction": 0.8, "bagging_fraction": 0.8, "bagging_freq": 1,
    "lambda_l2": 2.0, "verbosity": -1, "deterministic": True, "force_row_wise": True,
}
COLORS = ["Black", "Brown", "Golden", "Yellow", "Cream", "Gray", "White"]


def load(path):
    df = pd.read_csv(path)
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise SystemExit(f"{path} is missing columns: {', '.join(missing)}")
    if not df["AdoptionSpeed"].isin(range(CLASSES)).all():
        raise SystemExit("AdoptionSpeed must be 0-4 on every row")
    return df


def is_placeholder(df, path):
    return (df["PetID"].astype(str).str.startswith("PLACEHOLDER").any()
            or "placeholder" in str(Path(path).name).lower()
            or Path(path).resolve().parent.name.lower() == "placeholder")


def train_lgbm(x, y, rounds, seed):
    return lgb.train(dict(PARAMS, seed=seed), lgb.Dataset(x, label=y, feature_name=list(x.columns)), rounds)


def fit_lgbm(x_train, y_train, x_test, rounds, seed):
    return train_lgbm(x_train, y_train, rounds, seed).predict(x_test)


def fit_feed(x_train, y_train, x_test, rounds, seed):
    """The sponsor feed's model: only facts a lister cannot make worse on purpose."""
    return fit_lgbm(x_train[FEED_FEATURES], y_train, x_test[FEED_FEATURES], rounds, seed)


def fit_logistic(x_train, y_train, x_test, rounds, seed):
    numeric = [c for c in FEATURES if c not in CATEGORICAL]
    model = make_pipeline(
        ColumnTransformer([
            ("codes", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20), CATEGORICAL),
            ("numbers", StandardScaler(), numeric),
        ]),
        LogisticRegression(max_iter=3000),
    )
    model.fit(x_train, y_train)
    proba = np.zeros((len(x_test), CLASSES))
    proba[:, model[-1].classes_] = model.predict_proba(x_test)
    return proba


def qwk(y, predicted):
    return float(cohen_kappa_score(y, predicted, weights="quadratic", labels=list(range(CLASSES))))


def fit_thresholds(score, y):
    """Four cut points on the expected class that maximise QWK on (score, y)."""
    share = np.cumsum(np.bincount(y, minlength=CLASSES))[:-1] / len(y)
    cuts = np.quantile(score, share)
    best = qwk(y, np.searchsorted(cuts, score))
    for _ in range(3):
        for i in range(len(cuts)):
            low = cuts[i - 1] if i else score.min()
            high = cuts[i + 1] if i < len(cuts) - 1 else score.max()
            for candidate in np.linspace(low, high, 30):
                trial = cuts.copy()
                trial[i] = candidate
                value = qwk(y, np.searchsorted(trial, score))
                if value > best:
                    best, cuts = value, trial
    return cuts


def split(y, groups, folds, seed):
    """Stratified folds that keep each rescuer's listings together, so none leak into the test."""
    return StratifiedGroupKFold(folds, shuffle=True, random_state=seed).split(y, y, groups)


def cross_validate(x, y, groups, fit, rounds, seed):
    """Out-of-fold probabilities and labels. Thresholds only ever see the training folds."""
    proba = np.zeros((len(y), CLASSES))
    label = np.zeros(len(y), dtype=int)
    fold_of = np.zeros(len(y), dtype=int)
    expected = np.arange(CLASSES)
    for fold, (train, test) in enumerate(split(y, groups, 5, seed)):
        x_train, y_train = x.iloc[train], y[train]
        inner_score = np.zeros(len(train))
        for a, b in split(y_train, groups[train], 3, seed):
            inner_score[b] = fit(x_train.iloc[a], y_train[a], x_train.iloc[b], rounds, seed) @ expected
        proba[test] = fit(x_train, y_train, x.iloc[test], rounds, seed)
        label[test] = np.searchsorted(fit_thresholds(inner_score, y_train), proba[test] @ expected)
        fold_of[test] = fold
    return proba, label, fold_of


def majority(y, groups, seed):
    proba = np.zeros((len(y), CLASSES))
    label = np.zeros(len(y), dtype=int)
    fold_of = np.zeros(len(y), dtype=int)
    for fold, (train, test) in enumerate(split(y, groups, 5, seed)):
        counts = np.bincount(y[train], minlength=CLASSES)
        proba[test] = counts / counts.sum()
        label[test] = counts.argmax()
        fold_of[test] = fold
    return proba, label, fold_of


def calibration(truth, probability, bins=10):
    which = np.minimum((probability * bins).astype(int), bins - 1)
    table, error = [], 0.0
    for b in range(bins):
        mask = which == b
        if not mask.any():
            continue
        predicted, observed = float(probability[mask].mean()), float(truth[mask].mean())
        table.append({"bin": [b / bins, (b + 1) / bins], "count": int(mask.sum()),
                      "mean_predicted": predicted, "observed_rate": observed})
        error += mask.mean() * abs(predicted - observed)
    return {"expected_calibration_error": float(error), "bins": table}


def metrics(y, proba, label, fold_of):
    waits = (y == 4).astype(int)
    folds = [fold_of == f for f in range(5)]
    per_fold = {
        "quadratic_weighted_kappa": [qwk(y[m], label[m]) for m in folds],
        "accuracy": [float(accuracy_score(y[m], label[m])) for m in folds],
        "auc_waits_100_days": [float(roc_auc_score(waits[m], proba[m, 4])) for m in folds],
    }
    result = {k: {"mean": float(np.mean(v)), "std": float(np.std(v)), "folds": v} for k, v in per_fold.items()}
    result["accuracy_most_likely_class"] = float(accuracy_score(y, proba.argmax(axis=1)))
    result["brier_waits_100_days"] = float(brier_score_loss(waits, proba[:, 4]))
    result["calibration_waits_100_days"] = calibration(waits, proba[:, 4])
    return result


def read_labels(data_path):
    """Breed, colour and state names, if the Kaggle label files sit beside the data."""
    found = {}
    for key, filename, code, name in [
        ("breed", "breed_labels.csv", "BreedID", "BreedName"),
        ("color", "color_labels.csv", "ColorID", "ColorName"),
        ("state", "state_labels.csv", "StateID", "StateName"),
    ]:
        for folder in (Path(data_path).parent, Path(data_path).parent.parent):
            if (folder / filename).exists():
                table = pd.read_csv(folder / filename)
                found[key] = {int(c): str(n) for c, n in zip(table[code], table[name])}
                break
    return found


def feature_spec(df, data_path, placeholder):
    labels = read_labels(data_path)
    named = lambda key, code, word: [int(code), labels.get(key, {}).get(int(code), f"{word} {int(code)}")]
    breeds = {}
    for kind in (1, 2):
        seen = set(df.loc[df["Type"] == kind, "Breed1"].astype(int)) | {MIXED_BREED}
        options = [[c, "Mixed breed"] if c == MIXED_BREED else named("breed", c, "Breed code")
                   for c in seen if c != 0]
        breeds[str(kind)] = sorted(options, key=lambda o: (o[0] != MIXED_BREED, o[1]))
    mode = lambda column: int(df[column].mode().iloc[0])
    defaults = {c: mode(c) for c in [
        "Type", "Gender", "Color1", "MaturitySize", "FurLength", "Vaccinated", "Dewormed",
        "Sterilized", "Health", "State"]}
    defaults.update({"Name": "", "Description": "", "Age": int(df["Age"].median()), "Breed1": MIXED_BREED,
                     "Breed2": 0, "Color2": 0, "Color3": 0, "Quantity": 1, "Fee": 0,
                     "PhotoAmt": int(df["PhotoAmt"].median()), "VideoAmt": 0})
    return {
        "placeholder": placeholder,
        "features": FEATURES,
        "mixed_breed_code": MIXED_BREED,
        "class_days": CLASS_DAYS,
        "daily_cost_usd": DAILY_COST_USD,
        "defaults": defaults,
        "limits": {"Age": [0, 255], "Quantity": [1, 20], "Fee": [0, 3000], "PhotoAmt": [0, 30],
                   "VideoAmt": [0, 8], "description_length": 8000},
        "breeds": breeds,
        "states": [named("state", c, "State code") for c in sorted(df["State"].astype(int).unique())],
        "colors": [[i, labels.get("color", {}).get(i, name)] for i, name in enumerate(COLORS, 1)],
    }


def write_json(path, value, indent=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, indent=indent, separators=None if indent else (",", ":"), allow_nan=False)
    path.write_text(text, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--web-dir", type=Path, default=ROOT / "web")
    parser.add_argument("--reports-dir", type=Path, default=ROOT / "reports")
    parser.add_argument("--rounds", type=int, default=300, help="boosting rounds")
    parser.add_argument("--demo-animals", type=int, default=12)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    df = load(args.data).reset_index(drop=True)
    placeholder = bool(is_placeholder(df, args.data))
    suffix = "_PLACEHOLDER" if placeholder else ""
    x, y = featurize(df), df["AdoptionSpeed"].to_numpy().astype(int)
    # Used only to keep a rescuer on one side of each split, never as a feature.
    groups = df["RescuerID"].astype(str).to_numpy()

    results = {
        "majority_class": metrics(y, *majority(y, groups, args.seed)),
        "logistic_regression": metrics(y, *cross_validate(x, y, groups, fit_logistic, args.rounds, args.seed)),
        "lightgbm": metrics(y, *cross_validate(x, y, groups, fit_lgbm, args.rounds, args.seed)),
        "lightgbm_feed": metrics(y, *cross_validate(x, y, groups, fit_feed, args.rounds, args.seed)),
    }
    report = {
        "placeholder": placeholder,
        "warning": ("PLACEHOLDER: synthetic data. These numbers are meaningless and are not results."
                    if placeholder else None),
        "data_file": args.data.name,
        "rows": len(df),
        "rounds": args.rounds,
        "seed": args.seed,
        "params": PARAMS,
        "features": FEATURES,
        "feed_features": FEED_FEATURES,
        "class_counts": np.bincount(y, minlength=CLASSES).tolist(),
        "evaluation": "stratified 5-fold grouped by rescuer; QWK thresholds tuned by inner grouped 3-fold on training folds only",
        "models": results,
    }
    write_json(args.reports_dir / f"metrics{suffix}.json", report, indent=2)

    booster = train_lgbm(x, y, args.rounds, args.seed)
    feed_booster = train_lgbm(x[FEED_FEATURES], y, args.rounds, args.seed)

    # The site is public and the contest rules forbid republishing its data, so the demo
    # animals and the browser test rows are always invented, never taken from the data file.
    invented = make(200 + args.demo_animals, args.seed)
    demo, sample = invented.iloc[:args.demo_animals], invented.iloc[args.demo_animals:]

    web = args.web_dir
    write_json(web / "model" / f"model{suffix}.json", export_model(booster, FEATURES, placeholder))
    write_json(web / "model" / f"feed_model{suffix}.json", export_model(feed_booster, FEED_FEATURES, placeholder))
    write_json(web / "model" / f"feature_spec{suffix}.json", feature_spec(df, args.data, placeholder), indent=1)
    animals = [dict(p, id=f"demo-{i + 1}") for i, p in enumerate(profiles(demo))]
    write_json(web / "demo" / f"animals{suffix}.json",
               {"placeholder": placeholder, "animals": animals}, indent=1)

    xs = featurize(sample)
    rows = [{"profile": p, "features": f, "probs": pr, "feed_probs": fp} for p, f, pr, fp in
            zip(profiles(sample), xs.to_numpy().tolist(), booster.predict(xs).tolist(),
                feed_booster.predict(xs[FEED_FEATURES]).tolist())]
    write_json(web / "tests" / "fixtures" / f"predictions{suffix}.json",
               {"placeholder": placeholder, "rows": rows})

    if placeholder:
        print("\n*** PLACEHOLDER (synthetic) data: the numbers below are meaningless. ***")
    print(f"{'model':22}{'QWK':>8}{'accuracy':>10}{'AUC 100+':>10}{'ECE 100+':>10}")
    for name, m in results.items():
        print(f"{name:22}{m['quadratic_weighted_kappa']['mean']:8.3f}{m['accuracy']['mean']:10.3f}"
              f"{m['auc_waits_100_days']['mean']:10.3f}"
              f"{m['calibration_waits_100_days']['expected_calibration_error']:10.3f}")
    return report


if __name__ == "__main__":
    main()
