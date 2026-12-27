"""Write experiments/candidates.ipynb: candidate game rounds and waiting pets, with photos, as one zip."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = r'''
import shutil, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image
import make_game, photos, train
t0 = time.time()
base = next(p for p in (Path("/kaggle/input/competitions/petfinder-ai-fur-good"), Path("/kaggle/input/petfinder-ai-fur-good")) if p.exists()) / "petfinder-adoption-prediction"
def side(path):
    try:
        with Image.open(path) as im: return min(im.size)
    except OSError: return 0
def sizes(df, folder):
    with ThreadPoolExecutor(32) as pool: return np.array(list(pool.map(side, [base / folder / f"{p}-1.jpg" for p in df.PetID])))
df = train.load(base / "train/train.csv")
vectors = photos.embed([base / "train_images" / f"{p}-1.jpg" for p in df.PetID]); print("photos read", round(time.time() - t0), flush=True)
found, accuracy = make_game.rounds(df, sizes(df, "train_images"), 130, vectors)
print(len(found), "rounds; AI right on random pairs", round(accuracy.ai_right.mean(), 3), "on these", np.mean([f["ai"] == f["waited"] for f in found]).round(3), round(time.time() - t0))
out = Path("candidates"); (out / "photos").mkdir(parents=True)
games = []
for n, f in enumerate(found):
    pets = []
    for k, r in enumerate(f["rows"]):
        name = f"g{n:03}{'ab'[k]}.jpg"
        make_game.save_photo(base / "train_images" / f"{df.PetID[r]}-1.jpg", out / "photos" / name)
        pets.append({**make_game.pet(df.loc[r], make_game.SHOWN), "photo": name})
    games.append({"pets": pets, **{k: f[k] for k in ("waited", "ai", "why", "speeds")}})
test = pd.read_csv(base / "test/test.csv")
named = make_game.usable(test, sizes(test, "test_images")) & test.Name.map(make_game.display_name).ne("").to_numpy()
waiting = []
for n, (_, row) in enumerate(test[named].sample(60, random_state=7).iterrows()):
    name = f"w{n:02}.jpg"
    make_game.save_photo(base / "test_images" / f"{row.PetID}-1.jpg", out / "photos" / name)
    waiting.append({"id": f"w{n:02}", **make_game.pet(row, make_game.SCORED), "photo": name})
make_game.write(out / "rounds.json", {"rounds": games}); make_game.write(out / "waiting.json", {"pets": waiting}); make_game.write(out / "lessons.json", make_game.lessons(df))
shutil.make_archive("candidates", "zip", out); shutil.rmtree(out)
print("zip MB", round(Path("candidates.zip").stat().st_size / 1e6, 1), round(time.time() - t0))
'''
src = lambda n: f"%%writefile {n}\n" + (ROOT / "pipeline" / n).read_text(encoding="utf-8").rstrip()
texts = [src(n) for n in ("features.py", "export.py", "make_placeholder_data.py", "train.py", "photos.py", "make_game.py")] + [RUN.strip()]
compile(RUN, "run", "exec")
cells = [{"cell_type": "code", "id": f"c{i}", "metadata": {}, "execution_count": None, "outputs": [], "source": t.splitlines(True)} for i, t in enumerate(texts)]
(ROOT / "experiments/candidates.ipynb").write_text(json.dumps({"cells": cells, "nbformat": 4, "nbformat_minor": 5, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}}), encoding="utf-8")
