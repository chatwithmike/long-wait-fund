"""Does the first photo help predict the wait? Needs PyTorch and the contest photos, so it runs on Kaggle."""
import os

import numpy as np
import pandas as pd
from PIL import Image
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import train
from features import FEATURES, FEED_FEATURES

COMPONENTS = 24


def embed(paths):
    """960 numbers per photo from MobileNetV3-Large (torchvision, BSD licence). Missing photos become zeros."""
    import torch
    import torchvision

    mean, std = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)

    class Photos(torch.utils.data.Dataset):
        def __len__(self):
            return len(paths)

        def __getitem__(self, i):
            try:
                with Image.open(paths[i]) as image:
                    image.draft("RGB", (224, 224))  # decodes large photos at reduced size, much faster
                    small = np.asarray(image.convert("RGB").resize((224, 224), Image.BILINEAR), np.float32)
            except OSError:
                return torch.zeros(3, 224, 224)
            return torch.from_numpy(((small / 255 - mean) / std).transpose(2, 0, 1))

    weights = torchvision.models.MobileNet_V3_Large_Weights.IMAGENET1K_V2
    network = torchvision.models.mobilenet_v3_large(weights=weights)
    network.classifier = torch.nn.Identity()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    network.eval().to(device)
    with torch.inference_mode():
        batches = torch.utils.data.DataLoader(Photos(), batch_size=64, num_workers=os.cpu_count())
        return np.concatenate([network(b.to(device)).cpu().numpy() for b in batches])


def photo_columns(vectors, fit, index):
    """The photo as a few numbers. The squeeze is learned from the training rows only."""
    squeeze = make_pipeline(StandardScaler(), PCA(COMPONENTS, random_state=0)).fit(vectors[fit])
    return pd.DataFrame(squeeze.transform(vectors), index=index).add_prefix("photo")


def compare(x, y, groups, vectors, seed=42):
    """Out-of-fold chance of 100+ days, with and without the photo, on the same rescuer-grouped folds."""
    out = {name: np.zeros(len(y)) for name in ("All facts", "All facts + photo", "Feed facts", "Feed facts + photo")}
    for fit, held in train.split(y, groups, 5, seed):
        photo = photo_columns(vectors, fit, x.index)
        for name, columns in (("All facts", FEATURES), ("Feed facts", FEED_FEATURES)):
            for label, data in ((name, x[columns]), (name + " + photo", pd.concat([x[columns], photo], axis=1))):
                out[label][held] = train.train_lgbm(data.iloc[fit], y[fit], 300, seed).predict(data.iloc[held])[:, 4]
    return out


def swap_test(x, y, groups, vectors, tries=20, seed=42):
    """Share of listings outside the top 10% that get in by using the best of a few other pets' photos."""
    honest, cheating = np.zeros(len(y)), np.zeros(len(y))
    rng = np.random.default_rng(seed)
    for fit, held in train.split(y, groups, 5, seed):
        data = pd.concat([x[FEED_FEATURES], photo_columns(vectors, fit, x.index)], axis=1)
        model = train.train_lgbm(data.iloc[fit], y[fit], 300, seed)
        honest[held] = cheating[held] = model.predict(data.iloc[held])[:, 4]
        names = [c for c in data if c.startswith("photo")]
        for other in rng.choice(fit, tries, replace=False):
            swapped = data.iloc[held].copy()
            swapped[names] = data.iloc[other][names].to_numpy()
            cheating[held] = np.maximum(cheating[held], model.predict(swapped)[:, 4])
    line = np.sort(honest)[-int(len(y) * 0.10)]
    return float((cheating[honest < line] >= line).mean())


def gain(waits, groups, better, base, draws=300, seed=0):
    """AUC gain with a 95% interval, resampling whole rescuers."""
    rng = np.random.default_rng(seed)
    names, inverse = np.unique(groups, return_inverse=True)
    rows = np.split(np.argsort(inverse, kind="stable"), np.cumsum(np.bincount(inverse))[:-1])
    values = []
    for _ in range(draws):
        pick = np.concatenate([rows[k] for k in rng.integers(0, len(names), len(names))])
        values.append(roc_auc_score(waits[pick], better[pick]) - roc_auc_score(waits[pick], base[pick]))
    return (roc_auc_score(waits, better) - roc_auc_score(waits, base), *np.quantile(values, [0.025, 0.975]))
