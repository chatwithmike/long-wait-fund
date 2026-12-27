# Overlooked

A daily game that funds the shelter pets people scroll past. Players see two real pets and guess
which one was still waiting for a home after 100 days, playing against an AI. Then they meet the pets
that AI expects to wait longest and can sponsor one monthly. When a pet is adopted, the support moves
to the next pet. Everything runs in the visitor's browser. Payments, sponsors and adoptions are simulated.

Live demo: https://chatwithmike.github.io/long-wait-fund/

- **Play** (`index.html`): five pairs a day, the same for everyone, with a challenge link for friends.
- **Sponsor** (`sponsor.html`): pets ranked by predicted wait, capped monthly support that moves on.
- **Check a listing** (`checkup.html`): predicted wait for any listing and the changes that may shorten it.
- **The numbers** (`numbers.html`): an income estimate where every assumption can be changed.
- **Add-on** (`addon.html`): the game inside another site with one line of HTML.

The first two pages are in English and Bahasa Melayu.

## Models

Two LightGBM models trained on PetFinder.my Adoption Prediction data, checked on rescuers they had
never seen. The check-up's model uses all 23 listing facts. The sponsor page uses a second
one that ignores everything a lister could make worse to attract money (photos, text, name, fee,
medical status). The game's AI uses those same safe facts plus the photo, because no money depends on its picks. Numbers are in `reports/metrics.json` and the notebook. In the game, every AI pick
comes from a model that saw neither pet in training.

## Pet photos

Photos and pet details in the live demo are a small set from the contest's PetFinder.my data, credited to
PetFinder.my and used only to demonstrate this entry, as the organisers' FAQ allows. They are **not** covered by this
repository's MIT licence and are not included in this branch.

## Run it (Windows, Python 3.11, Node 22+)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m http.server 8000 --bind 127.0.0.1 --directory web
```

The game needs `web/demo/`. To build it, accept the contest rules on Kaggle, run
`experiments/build_candidates.py` and its notebook there, then
`python pipeline/pick_demo.py candidates.zip`.

To retrain, put the Adoption Prediction files in `data/petfinder-adoption-prediction/` and run
`python pipeline/train.py --data data/petfinder-adoption-prediction/train/train.csv`. Without them,
`python pipeline/make_placeholder_data.py` makes a stand-in; anything named `_PLACEHOLDER` is meaningless.

`python notebook/build_notebook.py --check <train.csv>` rebuilds the Kaggle notebook from these source
files and runs every cell. Edit the builder or the pipeline, never the `.ipynb`.

## Test

```powershell
python -m pytest
cd web; npm test
```

## Assumptions

- Days in care per AdoptionSpeed class 0-4: 1, 4, 19, 60, 100 (100 is a floor for "100+").
- Care cost: RM3 per animal per day. Game sponsor: RM0.05 per counted game.
- Check-up suggestions are correlations in past listings, not proven causes.
