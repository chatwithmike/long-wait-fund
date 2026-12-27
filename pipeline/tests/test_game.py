import numpy as np

import make_game
from make_placeholder_data import make


def test_rounds_are_fair_and_hide_nothing_from_the_player():
    df = make(3000, seed=5)
    df["Quantity"], df["Gender"] = 1, df["Gender"].clip(upper=2)
    vectors = np.random.default_rng(0).normal(size=(len(df), 30))
    vectors[:, 0] += 3 * (df["AdoptionSpeed"] == 4)
    found, accuracy = make_game.rounds(df, np.full(len(df), 400), 40, vectors)
    assert accuracy["ai_right"].mean() > 0.8 and any("photo" in f["why"] for f in found)
    assert len(found) >= 40 and len(accuracy)
    seen = [r for f in found for r in f["rows"]]
    assert len(seen) == len(set(seen))
    for f in found:
        a, b = f["rows"]
        assert df.Type[a] == df.Type[b] and df.RescuerID[a] != df.RescuerID[b]
        assert f["speeds"][f["waited"]] == 4 and f["speeds"][1 - f["waited"]] <= 2
        assert f["ai"] == int(f["days"][1] > f["days"][0])
    assert {f["waited"] for f in found} == {0, 1}


def test_small_photos_and_groups_are_left_out():
    df = make(50, seed=5)
    df["Quantity"], df["Gender"] = 1, 1
    df.loc[0, "Quantity"] = 2
    sizes = np.full(50, 400)
    sizes[1] = 299
    assert make_game.usable(df, sizes).tolist()[:3] == [False, False, True]


def test_names_with_numbers_or_adverts_are_dropped():
    assert make_game.display_name(" milo ") == "Milo"
    for bad in ["Call 0123456789", "No Name", "Urgent!!", None, "3 puppies", "A" * 40]:
        assert make_game.display_name(bad) == ""


def test_a_shown_pet_carries_no_ids_text_or_contact_details():
    row = make(5, seed=5).iloc[0].copy()
    row["Name"], row["Description"] = "Call 0123456789", "secret"
    shown = make_game.pet(row, make_game.SCORED)
    assert shown["name"] == "" and not {"PetID", "RescuerID", "Description"} & set(shown)
