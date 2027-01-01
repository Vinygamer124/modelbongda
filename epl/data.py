"""Tải và chuẩn hoá dữ liệu."""
import io
from pathlib import Path
import pandas as pd
import requests
from . import config as C

CACHE = Path("data")
HEADERS = {"User-Agent": "Mozilla/5.0 (epl-model)"}
COLS = ["date", "div", "season", "home", "away", "hg", "ag"]


def _get(url):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r


def fd_season(season, div):
    """Một file CSV football-data. Mùa cũ lấy cache, mùa hiện tại luôn tải lại."""
    path = CACHE / f"{div}_{season}.csv"
    if season == C.SEASON or not path.exists():
        try:
            path.write_bytes(_get(C.FD_URL.format(season=season, div=div)).content)
        except requests.RequestException as e:
            if not path.exists():
                raise
            print(f"[cảnh báo] dùng cache {path.name}: {e}")
    raw = pd.read_csv(io.BytesIO(path.read_bytes()), encoding="latin-1", on_bad_lines="skip")
    raw = raw.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    return pd.DataFrame({
        "date": pd.to_datetime(raw["Date"], dayfirst=True, format="mixed"),
        "div": div, "season": season,
        "home": raw["HomeTeam"], "away": raw["AwayTeam"],
        "hg": raw["FTHG"].astype(int), "ag": raw["FTAG"].astype(int),
    })


def history():
    frames = []
    for s in C.HISTORY:
        for d in ("E0", "E1"):
            frames.append(fd_season(s, d))
    return pd.concat(frames, ignore_index=True)


def fpl_fixtures():
    """380 trận mùa hiện tại từ API Fantasy Premier League."""
    boot = _get(C.FPL + "bootstrap-static/").json()
    names = {t["id"]: C.ALIASES.get(t["name"], t["name"]) for t in boot["teams"]}
    rows = []
    for f in _get(C.FPL + "fixtures/").json():
        done = f["team_h_score"] is not None and (f["finished"] or f.get("finished_provisional"))
        rows.append({
            "date": pd.to_datetime(f["kickoff_time"], utc=True).tz_localize(None) if f["kickoff_time"] else pd.NaT,
            "gw": f["event"], "div": "E0", "season": C.SEASON,
            "home": names[f["team_h"]], "away": names[f["team_a"]],
            "hg": f["team_h_score"] if done else None,
            "ag": f["team_a_score"] if done else None,
        })
    return pd.DataFrame(rows)


def fallback_fixtures():
    """Nếu FPL lỗi: lấy kết quả từ football-data, các cặp chưa đá được suy ra."""
    played = fd_season(C.SEASON, "E0")
    teams = sorted(set(played.home) | set(played.away))
    if len(teams) != 20:
        raise RuntimeError("Chưa đủ 20 đội trong dữ liệu dự phòng")
    done = set(zip(played.home, played.away))
    rest = [{"date": pd.NaT, "gw": None, "div": "E0", "season": C.SEASON, "home": h, "away": a,
             "hg": None, "ag": None} for h in teams for a in teams if h != a and (h, a) not in done]
    return pd.concat([played.assign(gw=None), pd.DataFrame(rest)], ignore_index=True)


def load():
    CACHE.mkdir(exist_ok=True)
    hist = history()
    try:
        season = fpl_fixtures()
    except (requests.RequestException, ValueError, KeyError) as e:
        print(f"[cảnh báo] FPL lỗi ({e}), chuyển sang football-data")
        season = fallback_fixtures()
    # Championship mùa này (nếu có) để Elo liên tục
    try:
        champ = fd_season(C.SEASON, "E1")
    except Exception:
        champ = pd.DataFrame(columns=COLS)
    season.to_csv(CACHE / "fixtures.csv", index=False)
    return hist, season, champ
