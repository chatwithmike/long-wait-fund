"""Stress-test the play check and the income estimate. Everything here is simulated and says so."""
import numpy as np
import pandas as pd

FASTEST, MEDIAN, SPREAD = 250, 500, 0.06  # the same limits as web/daily.js; a test keeps them equal


def counts(times):
    """Which games pass the timing rules. times: one row per game, five answer times in ms."""
    times = np.asarray(times, float)
    spread = times.std(axis=1) / times.mean(axis=1)
    return (times.min(axis=1) >= FASTEST) & (np.median(times, axis=1) >= MEDIAN) & (spread >= SPREAD)


def simulated_players(n=20000, seed=0):
    rng = np.random.default_rng(seed)
    people = np.exp(rng.normal(np.log(3000), 0.45, (n, 1)) + rng.normal(0, 0.4, (n, 5)))
    return {
        "People (about 3 s a pair)": people,
        "People in a hurry (about 1 s)": people / 3,
        "Bot, instant": rng.uniform(5, 80, (n, 5)),
        "Bot, fixed 2 s delay": 2000 + rng.normal(0, 15, (n, 5)),
        "Bot, copies human timing": np.exp(rng.normal(np.log(3000), 0.4, (n, 5))),
    }


def play_check_table():
    return pd.DataFrame([{"Player (simulated)": k, "Games that count": f"{counts(v).mean():.1%}"}
                         for k, v in simulated_players().items()])


def income(users, donor_rate, monthly_share, monthly_gift, one_off_gift, kept, plays, pledge, counted,
           checkup_rate, checkup_price, month, fee_rate=0.03, fee_fixed=1.0):
    """The same sums as web/income.js, in RM for one month."""
    net = lambda amount: np.maximum(0, amount * (1 - fee_rate) - fee_fixed)
    keep, donors = kept ** (1 / 12), users * donor_rate
    active = donors * monthly_share * (1 - keep ** month) / (1 - keep)
    return (active * net(monthly_gift) + donors * (1 - monthly_share) * net(one_off_gift)
            + users * plays * counted * pledge + users * checkup_rate * net(checkup_price))


def income_range(month=12, draws=20000, seed=0):
    """Money per 1,000 users when every assumption is uncertain at once. RM, one month."""
    rng = np.random.default_rng(seed)
    log = lambda low, high: np.exp(rng.uniform(np.log(low), np.log(high), draws))
    values = dict(donor_rate=log(0.002, 0.016), monthly_share=rng.uniform(0.1, 0.4, draws),
                  monthly_gift=rng.uniform(10, 30, draws), one_off_gift=rng.uniform(10, 40, draws),
                  kept=rng.uniform(0.4, 0.8, draws), plays=rng.uniform(2, 10, draws),
                  pledge=rng.choice([0, 0, 0.02, 0.05], draws), counted=rng.uniform(0.6, 0.95, draws),
                  checkup_rate=log(0.0005, 0.005), checkup_price=np.full(draws, 10.0))
    total = income(1000, month=month, **values)
    drivers = {k: float(pd.Series(v).corr(pd.Series(total), method="spearman")) for k, v in values.items() if np.std(v)}
    return total, drivers
