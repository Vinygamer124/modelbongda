"""Elo + Poisson (hiệu chỉnh Dixon-Coles) + Monte Carlo."""
import numpy as np
import pandas as pd
from . import config as C

MAXG = 10


def run_elo(matches):
    """Trả về Elo cuối và bảng trận kèm Elo TRƯỚC trận (không rò rỉ dữ liệu)."""
    elo, pre = {}, []
    matches = matches.sort_values("date", kind="stable")
    for m in matches.itertuples():
        rh = elo.setdefault(m.home, C.START_ELO[m.div])
        ra = elo.setdefault(m.away, C.START_ELO[m.div])
        pre.append((rh, ra))
        exp = 1 / (1 + 10 ** (-(rh + C.HOME_ADV - ra) / 400))
        res = 1.0 if m.hg > m.ag else 0.5 if m.hg == m.ag else 0.0
        margin = abs(m.hg - m.ag)
        mult = 1.0 if margin <= 1 else 1.5 if margin == 2 else (11 + margin) / 8
        delta = C.K * mult * (res - exp)
        elo[m.home], elo[m.away] = rh + delta, ra - delta
    out = matches.copy()
    out[["elo_h", "elo_a"]] = pd.DataFrame(pre, index=out.index)
    return elo, out


def _poisson_fit(x, y, iters=30):
    X = np.column_stack([np.ones_like(x), x])
    beta = np.array([np.log(y.mean()), 0.0])
    for _ in range(iters):
        mu = np.exp(X @ beta)
        beta += np.linalg.solve(X.T @ (X * mu[:, None]), X.T @ (y - mu))
    return beta


class GoalModel:
    def __init__(self, train):
        x = ((train.elo_h + C.HOME_ADV - train.elo_a) / 400).to_numpy(float)
        self.bh = _poisson_fit(x, train.hg.to_numpy(float))
        self.ba = _poisson_fit(x, train.ag.to_numpy(float))
        lh, la = self.rates(train.elo_h.to_numpy(), train.elo_a.to_numpy())
        h, a = train.hg.to_numpy(), train.ag.to_numpy()
        grid = np.linspace(-0.2, 0.1, 61)
        ll = []
        for rho in grid:
            tau = np.ones(len(h))
            for i, j, v in ((0, 0, 1 - lh * la * rho), (0, 1, 1 + lh * rho),
                            (1, 0, 1 + la * rho), (1, 1, np.full(len(h), 1 - rho))):
                mask = (h == i) & (a == j)
                tau[mask] = v[mask]
            ll.append(np.log(np.clip(tau, 1e-9, None)).sum())
        self.rho = float(grid[int(np.argmax(ll))])

    def rates(self, eh, ea):
        x = (np.asarray(eh, float) + C.HOME_ADV - np.asarray(ea, float)) / 400
        return np.exp(self.bh[0] + self.bh[1] * x), np.exp(self.ba[0] + self.ba[1] * x)

    def matrix(self, eh, ea):
        lh, la = self.rates(eh, ea)
        k = np.arange(MAXG + 1)
        fact = np.cumprod(np.r_[1, k[1:]]).astype(float)
        M = np.outer(np.exp(-lh) * lh ** k / fact, np.exp(-la) * la ** k / fact)
        r = self.rho
        M[:2, :2] *= np.array([[1 - lh * la * r, 1 + lh * r], [1 + la * r, 1 - r]])
        return M / M.sum()

    def predict(self, eh, ea):
        M = self.matrix(eh, ea)
        p = {"p_home": np.tril(M, -1).sum(), "p_draw": np.trace(M), "p_away": np.triu(M, 1).sum()}
        i, j = np.unravel_index(M.argmax(), M.shape)
        lh, la = self.rates(eh, ea)
        return {**p, "score": f"{i}-{j}", "score_prob": M[i, j], "xg_home": float(lh), "xg_away": float(la)}


def table(played, teams):
    t = {n: dict(team=n, P=0, W=0, D=0, L=0, GF=0, GA=0, Pts=-C.POINT_DEDUCTIONS.get(n, 0)) for n in teams}
    for m in played.itertuples():
        for team, f, a in ((m.home, m.hg, m.ag), (m.away, m.ag, m.hg)):
            r = t[team]
            r["P"] += 1; r["GF"] += f; r["GA"] += a
            r["W" if f > a else "D" if f == a else "L"] += 1
            r["Pts"] += 3 if f > a else 1 if f == a else 0
    df = pd.DataFrame(t.values())
    df["GD"] = df.GF - df.GA
    return df.sort_values(["Pts", "GD", "GF"], ascending=False).reset_index(drop=True)


def simulate(model, elo, current, remaining, n=None, seed=2026):
    n = n or C.N_SIMS
    rng = np.random.default_rng(seed)
    teams = list(current.team)
    idx = {t: i for i, t in enumerate(teams)}
    pts, gd, gf = (np.tile(current[c].to_numpy(float), (n, 1)) for c in ("Pts", "GD", "GF"))
    ratings = np.array([elo[t] for t in teams]) + rng.normal(0, C.RATING_NOISE, (n, len(teams)))
    for m in remaining.itertuples():
        h, a = idx[m.home], idx[m.away]
        lh, la = model.rates(ratings[:, h], ratings[:, a])
        hg, ag = rng.poisson(lh), rng.poisson(la)
        pts[:, h] += np.where(hg > ag, 3, (hg == ag) * 1)
        pts[:, a] += np.where(ag > hg, 3, (hg == ag) * 1)
        gd[:, h] += hg - ag; gd[:, a] += ag - hg
        gf[:, h] += hg; gf[:, a] += ag
    key = pts * 1e7 + (gd + 500) * 1e3 + gf + rng.random(pts.shape)
    rank = (-key).argsort(1).argsort(1)
    return pd.DataFrame({
        "team": teams, "elo": [elo[t] for t in teams], "exp_pts": pts.mean(0),
        "champion": (rank == 0).mean(0), "top4": (rank < 4).mean(0),
        "relegation": (rank >= 17).mean(0),
    }).sort_values(["champion", "exp_pts"], ascending=False).reset_index(drop=True)


def rps(model, matches):
    """Ranked Probability Score (càng thấp càng tốt) và tỉ lệ đoán đúng kết quả."""
    scores, hits = [], []
    for m in matches.itertuples():
        p = model.predict(m.elo_h, m.elo_a)
        probs = np.array([p["p_home"], p["p_draw"], p["p_away"]])
        real = 0 if m.hg > m.ag else 1 if m.hg == m.ag else 2
        obs = np.eye(3)[real]
        scores.append(((np.cumsum(probs) - np.cumsum(obs))[:2] ** 2).sum() / 2)
        hits.append(probs.argmax() == real)
    return (float(np.mean(scores)), float(np.mean(hits))) if scores else (None, None)
