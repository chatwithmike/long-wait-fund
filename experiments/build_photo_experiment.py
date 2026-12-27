"""Write experiments/photo_experiment.ipynb: what do photos add? Runs on Kaggle, where the photos are."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EMBED = r'''
import os, time, zipfile, io, json
from pathlib import Path
import numpy as np, pandas as pd, torch, torchvision
from PIL import Image
from torch.utils.data import Dataset, DataLoader
t0 = time.time()
base = next(p for p in (Path("/kaggle/input/competitions/petfinder-ai-fur-good"), Path("/kaggle/input/petfinder-ai-fur-good")) if p.exists())
print([p.name for p in base.iterdir()])
ad = base / "petfinder-adoption-prediction"
pw = next(p for p in base.iterdir() if "pawpularity" in p.name)
print([p.name for p in ad.iterdir()], [p.name for p in pw.iterdir()], [p.name for p in (ad / "test").iterdir()])
train_df = pd.read_csv(ad / "train/train.csv")
test_df = pd.read_csv(ad / "test/test.csv")
paw = pd.read_csv(pw / "train.csv")
paw_dir = pw / "train"
jobs = [("train", p, ad / f"train_images/{p}-1.jpg") for p in train_df.PetID]
jobs += [("test", p, ad / f"test_images/{p}-1.jpg") for p in test_df.PetID]
jobs += [("paw", p, paw_dir / f"{p}.jpg") for p in paw.Id]
weights = torchvision.models.MobileNet_V3_Large_Weights.IMAGENET1K_V2
net = torchvision.models.mobilenet_v3_large(weights=weights)
net.classifier = torch.nn.Identity()
device = "cuda" if torch.cuda.is_available() else "cpu"
net.eval().to(device)
mean = np.array([0.485, 0.456, 0.406], np.float32); std = np.array([0.229, 0.224, 0.225], np.float32)
class Photos(Dataset):
    def __len__(self): return len(jobs)
    def __getitem__(self, i):
        try:
            im = Image.open(jobs[i][2]); w, h = im.size
            im = im.convert("RGB").resize((224, 224), Image.BILINEAR)  # squash: the browser can do exactly this
        except Exception:
            return torch.zeros(3, 224, 224), 0, 0
        return torch.from_numpy(((np.asarray(im, np.float32) / 255 - mean) / std).transpose(2, 0, 1)), w, h
vecs, ws, hs = [], [], []
with torch.inference_mode():
    for n, (x, w, h) in enumerate(DataLoader(Photos(), batch_size=64, num_workers=os.cpu_count())):
        vecs.append(net(x.to(device)).cpu().numpy().astype(np.float32)); ws.append(w.numpy()); hs.append(h.numpy())
        if n % 50 == 0: print(n * 64, round(time.time() - t0), flush=True)
V, W, H = np.concatenate(vecs), np.concatenate(ws), np.concatenate(hs)
kind = np.array([j[0] for j in jobs])
print(device, V.shape, "missing photos:", {k: int((W[kind == k] == 0).sum()) for k in ("train", "test", "paw")}, round(time.time() - t0))
'''

WAIT = r'''
import train, lightgbm as lgb
from features import FEATURES, FEED_FEATURES, featurize
from sklearn.decomposition import PCA
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
df = train.load(ad / "train/train.csv")
x, y, g = featurize(df), df.AdoptionSpeed.to_numpy().astype(int), df.RescuerID.astype(str).to_numpy()
E = V[kind == "train"]; waits = (y == 4).astype(int)
oof = {k: np.zeros((len(y), 5)) for k in ("all", "feed", "all+photo", "feed+photo")}
photo_only = np.zeros(len(y))
for a, b in train.split(y, g, 5, 42):
    pca = make_pipeline(StandardScaler(), PCA(24, random_state=0)).fit(E[a])
    P = pd.DataFrame(pca.transform(E), columns=[f"photo{i}" for i in range(24)], index=x.index)
    photo_only[b] = make_pipeline(StandardScaler(), LogisticRegression(C=0.0005, max_iter=500)).fit(E[a], waits[a]).predict_proba(E[b])[:, 1]
    for name, cols in (("all", FEATURES), ("feed", FEED_FEATURES)):
        oof[name][b] = train.train_lgbm(x.iloc[a][cols], y[a], 300, 42).predict(x.iloc[b][cols])
        xp = pd.concat([x[cols], P], axis=1)
        oof[name + "+photo"][b] = train.train_lgbm(xp.iloc[a], y[a], 300, 42).predict(xp.iloc[b])
def boot(s1, s2, n=300):
    r = np.random.default_rng(0); ug, inv = np.unique(g, return_inverse=True); rows = [np.where(inv == k)[0] for k in range(len(ug))]
    d = []
    for _ in range(n):
        idx = np.concatenate([rows[k] for k in r.integers(0, len(ug), len(ug))])
        d.append(roc_auc_score(waits[idx], s1[idx]) - roc_auc_score(waits[idx], s2[idx]))
    return np.quantile(d, [.025, .975]).round(4)
print("AUC 100+ days, held-out rescuers"); print("photo only", round(roc_auc_score(waits, photo_only), 4))
for k, p in oof.items():
    top = np.argsort(-p[:, 4])[:len(y) // 10]
    print(k, "AUC", round(roc_auc_score(waits, p[:, 4]), 4), "top10%", round(waits[top].mean(), 4))
print("gain from photo, all:", boot(oof["all+photo"][:, 4], oof["all"][:, 4]))
print("gain from photo, feed:", boot(oof["feed+photo"][:, 4], oof["feed"][:, 4]))
print(round(time.time() - t0))
'''

PAIRS = r'''
# The game: two pets of one species, one waited 100+ days, the other went within a month. Who does the AI pick?
days = oof["feed"] @ np.array(train.CLASS_DAYS)
days_all = oof["all"] @ np.array(train.CLASS_DAYS)
r = np.random.default_rng(1)
ok = (df.PhotoAmt.to_numpy() > 0) & (df.Quantity.to_numpy() == 1)
hit, hit_all, n = 0, 0, 0
for t in (1, 2):
    for lo, hi in ((0, 3), (4, 12), (13, 400)):
        m = ok & (df.Type.to_numpy() == t) & df.Age.between(lo, hi).to_numpy()
        slow, fast = np.where(m & (y == 4))[0], np.where(m & (y <= 2))[0]
        i, j = r.choice(slow, 4000), r.choice(fast, 4000)
        acc = (days[i] > days[j]).mean(); hit += acc; hit_all += (days_all[i] > days_all[j]).mean(); n += 1
        print("type", t, "age", lo, hi, "slow", len(slow), "fast", len(fast), "AI right", round(acc, 3))
print("same-age-band pairs, mean:", round(hit / n, 3), "with all facts:", round(hit_all / n, 3))
'''

PAW = r'''
# Cover-photo picker: predict Pawpularity from the photo alone.
from sklearn.model_selection import KFold
Ep, yp = V[kind == "paw"], paw.Pawpularity.to_numpy(float)
flags = paw.drop(columns=["Id", "Pawpularity"]).to_numpy(float)
# near-duplicate photos must share a fold
N = Ep / np.linalg.norm(Ep, axis=1, keepdims=True); S = N @ N.T; parent = np.arange(len(yp))
def root(i):
    while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
    return i
for i, j in zip(*np.where(np.triu(S > 0.97, 1))): parent[root(i)] = root(j)
grp = np.array([root(i) for i in range(len(yp))]); print("duplicate groups", len(yp) - len(set(grp)))
from sklearn.model_selection import GroupKFold
from scipy.stats import spearmanr
res = {}
for alpha in (300, 3000, 10000, 30000):
    p = np.zeros(len(yp))
    for a, b in GroupKFold(5).split(Ep, yp, grp): p[b] = make_pipeline(StandardScaler(), Ridge(alpha=alpha)).fit(Ep[a], yp[a]).predict(Ep[b])
    res[alpha] = p
    print("ridge", alpha, "RMSE", round(np.sqrt(((p - yp) ** 2).mean()), 3), "spearman", round(spearmanr(p, yp).statistic, 4))
fl = np.zeros(len(yp))
for a, b in GroupKFold(5).split(Ep, yp, grp): fl[b] = Ridge().fit(flags[a], yp[a]).predict(flags[b])
print("mean baseline RMSE", round(yp.std(), 3), "| 12 flags RMSE", round(np.sqrt(((fl - yp) ** 2).mean()), 3))
p = min(res.values(), key=lambda q: ((q - yp) ** 2).mean())
q = r.integers(0, len(yp), (200000, 2)); q = q[np.abs(yp[q[:, 0]] - yp[q[:, 1]]) >= 10]
print("two photos 10+ points apart, better one chosen:", round(((p[q[:, 0]] > p[q[:, 1]]) == (yp[q[:, 0]] > yp[q[:, 1]])).mean(), 4))
print(round(time.time() - t0))
'''


def main():
    src = lambda n: f"%%writefile {n}\n" + (ROOT / "pipeline" / n).read_text(encoding="utf-8").rstrip()
    texts = [src(n) for n in ("features.py", "export.py", "make_placeholder_data.py", "train.py")] + [c.strip() for c in (EMBED, WAIT, PAIRS, PAW)]
    cells = [{"cell_type": "code", "id": f"c{i}", "metadata": {}, "execution_count": None, "outputs": [], "source": t.splitlines(True)} for i, t in enumerate(texts)]
    out = ROOT / "experiments/photo_experiment.ipynb"
    out.write_text(json.dumps({"cells": cells, "nbformat": 4, "nbformat_minor": 5, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}}), encoding="utf-8")
    for t in texts[4:]: compile(t, "cell", "exec")
    print(out)


main()
