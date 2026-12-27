import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

import plays

WEB = Path(__file__).resolve().parents[2] / "web"


def test_limits_match_the_browser():
    rules = re.search(r"fastest: ([\d.]+), median: ([\d.]+), spread: ([\d.]+)", (WEB / "daily.js").read_text(encoding="utf-8"))
    assert [float(v) for v in rules.groups()] == [plays.FASTEST, plays.MEDIAN, plays.SPREAD]


def test_obvious_bots_fail_and_people_pass():
    groups = {k: plays.counts(v).mean() for k, v in plays.simulated_players(4000).items()}
    assert groups["People (about 3 s a pair)"] > 0.97
    assert groups["Bot, instant"] == 0 and groups["Bot, fixed 2 s delay"] < 0.01


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_income_matches_the_browser():
    code = "const I=require('./income.js');console.log(JSON.stringify([1,12].map(m=>[I.month({},m).total,I.month(I.CAUTIOUS,m).total])))"
    browser = json.loads(subprocess.run(["node", "-e", code], cwd=WEB, capture_output=True, text=True, check=True).stdout)
    base = dict(users=1000, monthly_share=0.27, monthly_gift=15, one_off_gift=20, plays=6, counted=0.8, checkup_price=10)
    for month, (normal, cautious) in zip((1, 12), browser):
        assert plays.income(**base, donor_rate=0.016, kept=0.71, pledge=0.05, checkup_rate=0.005, month=month) == pytest.approx(normal)
        assert plays.income(**base, donor_rate=0.004, kept=0.5, pledge=0, checkup_rate=0.001, month=month) == pytest.approx(cautious)
