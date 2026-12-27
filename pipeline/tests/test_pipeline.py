import json

import numpy as np
import pandas as pd
import pytest

import train
from export import evaluate_model, export_model
from features import COLUMNS, FEATURES, FEED_FEATURES, LISTER_CONTROLLED, featurize
from make_placeholder_data import make


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("run")
    csv = tmp / "placeholder" / "train.csv"
    csv.parent.mkdir()
    make(700, seed=1).to_csv(csv, index=False)
    report = train.main(["--data", str(csv), "--web-dir", str(tmp / "web"),
                         "--reports-dir", str(tmp / "reports"), "--rounds", "25"])
    return tmp, csv, report


def test_placeholder_columns_match_the_real_schema():
    assert list(make(50, seed=3).columns) == COLUMNS


def test_identifiers_are_not_features():
    assert not {"RescuerID", "PetID", "AdoptionSpeed"} & set(FEATURES)
    assert {"PhotoAmt", "description_length"} <= set(FEATURES)


def test_text_features():
    frame = make(3, seed=2)
    frame["Name"] = ["No Name", None, "Milo"]
    frame["Description"] = ["  two words  ", None, "a\n\nb c"]
    x = featurize(frame)
    assert x["has_name"].tolist() == [0, 0, 1]
    assert x["description_length"].tolist() == [9, 0, 6]
    assert x["description_words"].tolist() == [2, 0, 3]


def test_end_to_end_outputs_are_labelled_placeholder(run):
    tmp, _, report = run
    for path in ["web/model/model", "web/model/feed_model", "web/model/feature_spec", "web/demo/animals",
                 "web/tests/fixtures/predictions", "reports/metrics"]:
        assert (tmp / f"{path}_PLACEHOLDER.json").exists(), path
        assert not (tmp / f"{path}.json").exists(), path
    assert report["placeholder"] is True and "meaningless" in report["warning"]
    assert set(report["models"]) == {"majority_class", "logistic_regression", "lightgbm", "lightgbm_feed"}
    for model in report["models"].values():
        assert -1 <= model["quadratic_weighted_kappa"]["mean"] <= 1
        assert 0 <= model["auc_waits_100_days"]["mean"] <= 1
        assert model["calibration_waits_100_days"]["bins"]
    assert report["models"]["majority_class"]["auc_waits_100_days"]["mean"] == pytest.approx(0.5)


def test_exported_json_reproduces_lightgbm(run):
    _, csv, _ = run
    df = pd.read_csv(csv)
    x, y = featurize(df), df["AdoptionSpeed"].to_numpy()
    booster = train.train_lgbm(x, y, 40, seed=0)
    model = json.loads(json.dumps(export_model(booster, FEATURES, True)))
    rows = x.iloc[:200]
    ours = np.array([evaluate_model(model, r) for r in rows.to_numpy().tolist()])
    np.testing.assert_allclose(ours, booster.predict(rows), rtol=0, atol=1e-6)


def test_shipped_json_reproduces_fixture(run):
    tmp, _, _ = run
    model = json.loads((tmp / "web/model/model_PLACEHOLDER.json").read_text())
    fixture = json.loads((tmp / "web/tests/fixtures/predictions_PLACEHOLDER.json").read_text())
    assert len(fixture["rows"]) == 200
    for row in fixture["rows"]:
        np.testing.assert_allclose(evaluate_model(model, row["features"]), row["probs"], rtol=0, atol=1e-6)


def test_feed_model_ignores_everything_a_lister_can_make_worse(run):
    tmp, _, _ = run
    model = json.loads((tmp / "web/model/feed_model_PLACEHOLDER.json").read_text())
    assert model["features"] == FEED_FEATURES
    assert set(LISTER_CONTROLLED) < set(FEATURES) and not set(LISTER_CONTROLLED) & set(FEED_FEATURES)
    frame = make(100, seed=4)
    stripped = frame.assign(PhotoAmt=0, VideoAmt=0, Fee=3000, Name=None, Description=None,
                            Vaccinated=2, Dewormed=2, Sterilized=2)
    score = lambda df: [evaluate_model(model, r) for r in featurize(df)[FEED_FEATURES].to_numpy().tolist()]
    assert score(frame) == score(stripped)


def test_no_rescuer_is_on_both_sides_of_a_split():
    df = make(700, seed=1)
    y, groups = df["AdoptionSpeed"].to_numpy(), df["RescuerID"].to_numpy()
    for fit, held_out in train.split(y, groups, 5, seed=0):
        assert not set(groups[fit]) & set(groups[held_out])


def test_contest_data_never_reaches_the_published_site(tmp_path):
    df = make(700, seed=1)
    df["Name"], df["Description"] = "SECRETNAME", "SECRETTEXT call 012-345"
    df["PetID"] = df["PetID"].str.replace("PLACEHOLDER", "SECRETPET")
    df["RescuerID"] = df["RescuerID"].str.replace("PLACEHOLDER", "SECRETRESCUER")
    df["Age"] = 199
    csv = tmp_path / "train.csv"
    df.to_csv(csv, index=False)
    train.main(["--data", str(csv), "--web-dir", str(tmp_path / "web"),
                "--reports-dir", str(tmp_path / "reports"), "--rounds", "5"])
    published = list((tmp_path / "web").rglob("*.json"))
    assert (tmp_path / "web/demo/animals.json") in published
    for path in published:
        assert "SECRET" not in path.read_text(encoding="utf-8"), path
    animals = json.loads((tmp_path / "web/demo/animals.json").read_text(encoding="utf-8"))["animals"]
    assert animals and all(a["Age"] != 199 for a in animals)


def test_missing_columns_are_refused(tmp_path):
    path = tmp_path / "bad.csv"
    make(20, seed=1).drop(columns="Fee").to_csv(path, index=False)
    with pytest.raises(SystemExit, match="Fee"):
        train.load(path)
