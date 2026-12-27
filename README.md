# Long-Wait Fund

A static demo that predicts how long a shelter animal may wait for a home, ranks animals for
sponsorship and offers a paid (simulated) profile check-up. All inference runs in the browser.

Live demo: https://chatwithmike.github.io/long-wait-fund/

The shipped model is trained on the PetFinder.my Adoption Prediction data. Tested on rescuers it
had never seen, it scores AUC of about 0.75 for waits of 100+ days (logistic regression: 0.70). Full
numbers are in `reports/metrics.json`; other library versions split the folds a little differently. The sponsor feed
uses a second model (AUC about 0.72) that ignores photos, text, fee and other facts a lister could make worse
on purpose to attract donations. The demo animals are invented and payments are simulated.

To see the site with the shipped model, only the last command below is needed. The ones before it
build a stand-in model from synthetic data; anything named `_PLACEHOLDER` is meaningless.

## Run it (Windows, Python 3.11)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python pipeline/make_placeholder_data.py
python pipeline/train.py --data data/placeholder/train.csv
python -m http.server 8000 --bind 127.0.0.1 --directory web
```

Open http://127.0.0.1:8000. Opening the HTML files directly does not work, because browsers
will not load the model from `file://`.

## Real data

After accepting the contest rules on Kaggle, put the Adoption Prediction files in
`data/petfinder-adoption-prediction/` and run:

```powershell
python pipeline/train.py --data data/petfinder-adoption-prediction/train/train.csv
```

Real outputs have no `_PLACEHOLDER` suffix and the site and tests prefer them. Breed, colour
and state names are read from the Kaggle `*_labels.csv` files if present. The contest
rules forbid republishing its data, so `web/demo/` and `web/tests/fixtures/` only ever hold
invented animals, and a test enforces it.

## Kaggle notebook

```powershell
python notebook/build_notebook.py --check data/placeholder/train.csv
```

This writes `notebook/long_wait_fund.ipynb` from the pipeline source and runs every cell. Edit
the builder or the pipeline, never the `.ipynb`.

## Test

```powershell
python -m pytest
cd web; npm test
```

`npm test` needs Node 22 or newer and the model files written by `train.py`.

## Assumptions

- Days in care per AdoptionSpeed class 0-4: 1, 4, 19, 60, 100 (100 is a floor for "100+").
- Care cost: $0.70 per animal per day, adjustable on the feed page.
- Check-up suggestions are correlations in past listings, not proven causes.

Metrics are written to `reports/metrics*.json`.
