"""Fill web/demo with real listing facts but plain coloured stand-in photos, for local testing only."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image
sys.path.insert(0, "pipeline")
import make_game, train
df = train.load("data/petfinder-adoption-prediction/train/train.csv")
found, acc = make_game.rounds(df, np.where(df.PhotoAmt > 0, 400, 0), 70)
print(acc.groupby("Type").ai_right.mean(), acc.ai_right.mean())
out = Path("web/demo"); (out / "photos").mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(0)
def photo(name):
    Image.new("RGB", (480, 480), tuple(int(c) for c in rng.integers(90, 220, 3))).save(out / "photos" / name); return name
games = [{"pets": [{**make_game.pet(df.loc[r], make_game.SHOWN), "photo": photo(f"g{n}{'ab'[k]}.jpg")} for k, r in enumerate(f["rows"])],
          **{k: f[k] for k in ("waited", "ai", "why", "speeds")}} for n, f in enumerate(found[:70])]
some = df[(df.Quantity == 1) & (df.Gender < 3)].sample(18, random_state=1)
pets = [{"id": f"w{n}", **make_game.pet(r, make_game.SCORED), "photo": photo(f"w{n}.jpg")} for n, (_, r) in enumerate(some.iterrows())]
make_game.write(out / "rounds.json", {"rounds": games}); make_game.write(out / "waiting.json", {"pets": pets}); make_game.write(out / "lessons.json", make_game.lessons(df))
print(json.dumps(make_game.lessons(df), indent=0))
print("AI score on these rounds", np.mean([g["ai"] == g["waited"] for g in games]))
