"""Write a clearly SYNTHETIC stand-in with the PetFinder train.csv columns.

The labels come from an invented formula plus noise, so that the app has something to show.
Nothing learned from this file says anything about real animals.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from features import COLUMNS

ROOT = Path(__file__).resolve().parents[1]
NAMES = ["Milo", "Luna", "Coco", "Bruno", "Mimi", "Tiger", "Bella", "Oyen", "Lucky", "Snowy",
         "Kiki", "Max", "Nala", "Pepper", "Boba", "Ginger"]
SENTENCES = [
    "This is made-up sample text.", "Friendly and playful.", "Enjoys a quiet corner.",
    "Gets along with other animals.", "Eats well and uses the litter area.",
    "Looking for a patient family.", "Loves a gentle scratch behind the ears.",
    "Rescued and now resting at a foster home.",
]


def make(rows, seed):
    rng = np.random.default_rng(seed)
    pick = lambda values, p=None: rng.choice(values, size=rows, p=p)
    kind = pick([1, 2])
    mixed = rng.random(rows) < 0.6
    breed1 = np.where(mixed, 307, np.where(kind == 1, pick([20, 103, 109, 141]), pick([264, 265, 266, 285])))
    age = np.minimum(rng.geometric(1 / 11, rows), 180)
    photos = np.minimum(rng.poisson(3.2, rows), 20)
    sentences = rng.poisson(3, rows)
    descriptions = [" ".join(rng.choice(SENTENCES, size=n)) for n in sentences]
    vaccinated = pick([1, 2, 3], [0.4, 0.45, 0.15])
    dewormed = pick([1, 2, 3], [0.55, 0.32, 0.13])
    fee = np.where(rng.random(rows) < 0.82, 0, pick([20, 50, 100, 200, 350]))
    length = np.array([len(d) for d in descriptions])
    latent = (
        0.011 * np.minimum(age, 72) - 0.22 * np.minimum(photos, 8) - 0.0022 * np.minimum(length, 400)
        - 0.25 * (vaccinated == 1) - 0.15 * (dewormed == 1) + 0.002 * fee + 0.3 * mixed
        + rng.normal(0, 1.1, rows)
    )
    speed = np.searchsorted(np.quantile(latent, [0.03, 0.24, 0.51, 0.72]), latent)
    frame = pd.DataFrame({
        "Type": kind,
        "Name": np.where(rng.random(rows) < 0.9, pick(NAMES), ""),
        "Age": age,
        "Breed1": breed1,
        "Breed2": np.where(rng.random(rows) < 0.2, 307, 0),
        "Gender": pick([1, 2, 3], [0.38, 0.48, 0.14]),
        "Color1": pick(range(1, 8)),
        "Color2": pick([0, 2, 5, 6, 7]),
        "Color3": pick([0, 7], [0.8, 0.2]),
        "MaturitySize": pick([1, 2, 3, 4], [0.23, 0.68, 0.08, 0.01]),
        "FurLength": pick([1, 2, 3], [0.6, 0.33, 0.07]),
        "Vaccinated": vaccinated,
        "Dewormed": dewormed,
        "Sterilized": pick([1, 2, 3], [0.2, 0.68, 0.12]),
        "Health": pick([1, 2, 3], [0.965, 0.03, 0.005]),
        "Quantity": np.where(rng.random(rows) < 0.8, 1, pick([2, 3, 4, 6])),
        "Fee": fee,
        "State": pick([41326, 41401, 41327], [0.6, 0.27, 0.13]),
        "RescuerID": [f"PLACEHOLDER-R{i % 300:04d}" for i in range(rows)],
        "VideoAmt": pick([0, 1], [0.96, 0.04]),
        "Description": descriptions,
        "PetID": [f"PLACEHOLDER-{i:06d}" for i in range(rows)],
        "PhotoAmt": photos,
        "AdoptionSpeed": speed,
    })
    return frame[COLUMNS]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "placeholder" / "train.csv")
    parser.add_argument("--rows", type=int, default=4000)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    make(args.rows, args.seed).to_csv(args.out, index=False)
    print(f"Wrote {args.rows} SYNTHETIC placeholder rows to {args.out}")


if __name__ == "__main__":
    main()
