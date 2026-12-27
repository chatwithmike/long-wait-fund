"""Build the daily game's rounds and the sponsor page's pets from the contest data.

Every AI pick comes from a fold model that never saw either pet. Rounds are drawn without looking at
whether the AI was right, so its score in the game is an honest one. Outputs hold no pet or rescuer
IDs, no descriptions and no locations beyond the state code the model needs.
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

import photos
import train
from features import FEED_FEATURES, NUMERIC_FIELDS, clean_text, featurize

AGE_BANDS = [-1, 3, 12, 48, 1000]
FACTS = {
    "age": ["Age"], "breed": ["Breed1", "Breed2", "is_mixed"], "size": ["MaturitySize"],
    "coat": ["Color1", "Color2", "Color3", "FurLength"], "sex": ["Gender"], "health": ["Health"],
    "location": ["State"], "photo": [f"photo{i}" for i in range(photos.COMPONENTS)],
}
SHOWN = ["Type", "Age", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3", "MaturitySize", "FurLength", "Health"]
SCORED = SHOWN + ["Quantity", "State"]


def display_name(value):
    """A short plain name, or nothing: some listings put phone numbers or adverts in the name."""
    name = clean_text(value)
    plain = re.fullmatch(r"[^\W\d_][^\W\d_' .-]{1,13}", name)
    return name.title() if plain and not re.search(r"no name|unnamed|puppy|kitten|adopt|urgent", name, re.I) else ""


def usable(df, sizes):
    """One animal, with a first photo large enough to show. sizes: smaller side in pixels, 0 if missing."""
    return ((df["Quantity"] == 1) & (df["Gender"] < 3) & (np.asarray(sizes) >= 300)).to_numpy()


def expected_days(model, x):
    return model.predict(x) @ np.array(train.CLASS_DAYS)


def rounds(df, sizes, count, vectors=None, seed=42):
    """Pairs of the same species and age band: one gone within 30 days, one still waiting after 100.

    With photo vectors, the AI looks at the photo too, as the player does. No money depends on this model.
    """
    facts, y = featurize(df)[FEED_FEATURES], df["AdoptionSpeed"].to_numpy().astype(int)
    groups = df["RescuerID"].astype(str).to_numpy()
    band = pd.cut(df["Age"], AGE_BANDS, labels=False).to_numpy()
    kind, ok = df["Type"].to_numpy(), usable(df, sizes)
    rng, found, accuracy = np.random.default_rng(seed), [], []
    for fit, held in train.split(y, groups, 5, seed):
        x = facts if vectors is None else pd.concat([facts, photos.photo_columns(vectors, fit, facts.index)], axis=1)
        model = train.train_lgbm(x.iloc[fit], y[fit], 300, seed)
        days = np.zeros(len(y))
        days[held] = expected_days(model, x.iloc[held])
        cells = []
        for t in (1, 2):
            for b in range(4):
                here = held[ok[held] & (kind[held] == t) & (band[held] == b)]
                slow, fast = here[y[here] == 4], here[y[here] <= 2]
                if len(slow) >= 5 and len(fast) >= 5:
                    cells.append((slow, fast))
                    i, j = rng.choice(slow, 2000), rng.choice(fast, 2000)
                    accuracy.append((t, b, float((days[i] > days[j]).mean())))
        used = set()
        for n in range(count // 5 + 1):
            slow, fast = cells[n % len(cells)]
            for _ in range(200):
                i, j = int(rng.choice(slow)), int(rng.choice(fast))
                if i not in used and j not in used and groups[i] != groups[j]:
                    break
            else:
                continue
            used |= {i, j}
            pair = [i, j] if rng.random() < 0.5 else [j, i]
            pick = int(days[pair[1]] > days[pair[0]])
            # Why the AI chose it: swap one fact at a time for the other pet's and see what moves.
            chosen, other = x.iloc[[pair[pick]]], x.iloc[[pair[1 - pick]]]
            gains = {}
            for fact, columns in FACTS.items():
                if columns[0] not in x:
                    continue
                swapped = chosen.copy()
                swapped[columns] = other[columns].to_numpy()
                gains[fact] = float(expected_days(model, chosen)[0] - expected_days(model, swapped)[0])
            why = [f for f, g in sorted(gains.items(), key=lambda g: -g[1]) if g >= 1][:2]
            found.append({"rows": pair, "waited": pair.index(i), "ai": pick, "why": why,
                          "days": [round(float(days[p]), 1) for p in pair], "speeds": [int(y[p]) for p in pair]})
    rng.shuffle(found)
    return found, pd.DataFrame(accuracy, columns=["Type", "band", "ai_right"])


def pet(row, fields):
    return {"name": display_name(row["Name"]), **{f: int(row[f]) for f in fields}}


def save_photo(source, target, side=480):
    image = Image.open(source).convert("RGB")
    image.thumbnail((side, side * 1.25))
    clean = Image.new("RGB", image.size)
    clean.paste(image)  # drops camera metadata
    clean.save(target, quality=78, optimize=True)


def contact_sheets(photos, folder, columns=10, rows=5, side=150):
    """Numbered grids, so a person can reject photos that show people, text or distressing injuries."""
    sheets = []
    for start in range(0, len(photos), columns * rows):
        sheet = Image.new("RGB", (columns * side, rows * side), "white")
        draw = ImageDraw.Draw(sheet)
        for k, (label, path) in enumerate(photos[start:start + columns * rows]):
            image = Image.open(path).convert("RGB")
            image.thumbnail((side, side))
            at = ((k % columns) * side, (k // columns) * side)
            sheet.paste(image, at)
            draw.rectangle([at[0], at[1], at[0] + 42, at[1] + 14], fill="black")
            draw.text((at[0] + 3, at[1] + 1), label, fill="yellow")
        sheets.append(Path(folder) / f"sheet_{len(sheets) + 1}.png")
        sheet.save(sheets[-1])
    return sheets


def share_waiting(df, mask):
    waits = df.loc[mask, "AdoptionSpeed"].eq(4)
    return {"share": round(float(waits.mean()), 3), "n": int(mask.sum())}


def lessons(df):
    """What the data says about who gets passed over. Shares still waiting after 100 days."""
    dog, cat, age = df["Type"] == 1, df["Type"] == 2, df["Age"]
    short, long = df["FurLength"] == 1, df["FurLength"] == 3
    mixed = (df["Breed1"] == 307) | (df["Breed2"] != 0)
    pairs = {
        "dog_age": (dog & age.between(4, 48), dog & (age <= 3)),
        "cat_age": (cat & age.between(4, 48), cat & (age <= 3)),
        "dog_mixed": (dog & mixed, dog & ~mixed),
        "dog_black": (dog & (df["Color1"] == 1), dog & (df["Color1"] != 1)),
        "cat_black": (cat & (df["Color1"] == 1), cat & (df["Color1"] != 1)),
        "fur": (short, long),
        "one_photo": (df["PhotoAmt"] == 1, df["PhotoAmt"] >= 5),
    }
    return {k: {"a": share_waiting(df, a), "b": share_waiting(df, b)} for k, (a, b) in pairs.items()}


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


assert set(SCORED) <= set(NUMERIC_FIELDS)
