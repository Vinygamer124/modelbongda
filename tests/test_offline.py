"""Chạy toàn bộ pipeline trên dữ liệu giả, không cần mạng."""
import os, sys, tempfile
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
from epl import config as C, data

rng = np.random.default_rng(1)
teams = [f"T{i:02d}" for i in range(20)]


def fake(season, n):
    pairs = [(h, a) for h in teams for a in teams if h != a]
    rng.shuffle(pairs)
    return pd.DataFrame([{"date": pd.Timestamp("2020-08-01") + pd.Timedelta(days=i // 10),
                          "div": "E0", "season": season, "home": h, "away": a,
                          "hg": rng.poisson(1.5), "ag": rng.poisson(1.2)} for i, (h, a) in enumerate(pairs[:n])])


def load():
    hist = pd.concat([fake(s, 380) for s in C.HISTORY], ignore_index=True)
    season = fake(C.SEASON, 380).assign(gw=1)
    season[["hg", "ag"]] = season[["hg", "ag"]].astype(float)
    season.loc[190:, ["hg", "ag"]] = np.nan
    return hist, season, pd.DataFrame(columns=data.COLS)


data.load = load
os.chdir(tempfile.mkdtemp())
sys.argv = ["main.py", "--sims", "2000"]
main.main()
s = pd.read_csv("output/season_forecast.csv")
p = pd.read_csv("output/predictions.csv")
assert abs(s.champion.sum() - 1) < 1e-9
assert abs(s.top4.sum() - 4) < 1e-9
assert np.allclose(p[["p_home", "p_draw", "p_away"]].sum(axis=1), 1)
assert len(list(Path("output").glob("*.png"))) == 5
print("OK")
