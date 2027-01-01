import argparse
import json
from datetime import date
from pathlib import Path
import pandas as pd
from epl import config as C, data, model, plots


def main():
    ap = argparse.ArgumentParser(description="Mô hình xác suất Premier League")
    ap.add_argument("--sims", type=int, default=C.N_SIMS)
    ap.add_argument("--match", nargs=2, metavar=("CHU_NHA", "KHACH"), help="dự đoán một trận bất kỳ")
    args = ap.parse_args()
    out = Path("output")
    out.mkdir(exist_ok=True)

    hist, season, champ = data.load()
    played = season.dropna(subset=["hg", "ag"]).astype({"hg": int, "ag": int})
    remaining = season[season.hg.isna()].sort_values("date")
    parts = [d for d in (hist, champ, played) if len(d)]
    elo, rated = model.run_elo(pd.concat(parts, ignore_index=True))

    # Huấn luyện mô hình bàn thắng chỉ trên các mùa trước, bỏ mùa đầu (Elo chưa ổn định)
    train = rated[(rated.season != C.SEASON) & (rated.season != C.HISTORY[0])]
    gm = model.GoalModel(train)
    teams = sorted(set(season.home) | set(season.away))
    for t in teams:
        elo.setdefault(t, C.START_ELO["E1"])

    if args.match:
        h, a = args.match
        if h not in elo or a not in elo:
            ap.error(f"Tên đội hợp lệ: {', '.join(teams)}")
        for k, v in gm.predict(elo[h], elo[a]).items():
            print(f"{k:12} {v:.3f}" if not isinstance(v, str) else f"{k:12} {v}")
        return

    preds = pd.DataFrame([{"date": m.date, "gw": m.gw, "home": m.home, "away": m.away,
                           **gm.predict(elo[m.home], elo[m.away])} for m in remaining.itertuples()])
    standings = model.table(played, teams)
    sim = model.simulate(gm, elo, standings, remaining, args.sims)

    now = rated[(rated.season == C.SEASON) & (rated["div"] == "E0")]
    results = pd.DataFrame([{"date": m.date, "home": m.home, "away": m.away, "result": f"{m.hg}-{m.ag}",
                             **gm.predict(m.elo_h, m.elo_a)} for m in now.itertuples()])
    score_rps, acc = model.rps(gm, now)

    sim.to_csv(out / "season_forecast.csv", index=False)
    standings.to_csv(out / "standings.csv", index=False)
    preds.to_csv(out / "predictions.csv", index=False)
    results.to_csv(out / "results_vs_model.csv", index=False)
    (out / "metrics.json").write_text(json.dumps(
        {"updated": str(date.today()), "played": len(played), "rps": score_rps, "accuracy": acc}, indent=2))
    plots.export_all(out, date.today().strftime("%d/%m/%Y"), sim, standings, preds)

    print(f"Đã đá {len(played)} trận, còn {len(remaining)} trận.")
    if acc is not None:
        print(f"Mùa này: RPS {score_rps:.4f}, đúng kết quả {acc:.1%}")
    print(sim.head(6).to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print(f"Kết quả nằm trong thư mục {out}/")


if __name__ == "__main__":
    main()
