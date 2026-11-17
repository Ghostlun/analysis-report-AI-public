"""Market stability monitor for KXBTC15M. Offline, read-only: market CSV (and optionally live orders) in, tables out.

Per market, using snapshots in the entry window (20 <= seconds left <= 300):
  flip   leader at the first window snapshot (BRTI vs strike) lost at settlement
  vol    std of 15 s BRTI changes
  rng    BRTI max - min
  cross  BRTI crossed the strike inside the window
  wide   chosen-side spread (ask - bid) > 0.0015 at the first window snapshot
"""
import numpy as np
import pandas as pd

from paths import MARKET_CSV, ORDERS_CSV, OUT_ACTUAL

WIDE_SPREAD = 0.0015
ALERT_FLIP_RATE = 0.30  # leader loses > 30% of markets in the lookback (baseline over Oct 21 - Nov 10 is about 20%)
ALERT_CONSEC_LOSSES = 3


def market_table():
    d = pd.read_csv(MARKET_CSV)
    d["ts"] = pd.to_datetime(d.collected_at_utc, utc=True, format="ISO8601")
    d = d[d.reference_price_usd.notna() & d.official_settlement_result.isin(["yes", "no"])].copy()
    d["diff"] = d.reference_price_usd - d.floor_strike
    d["step"] = d.sort_values(["ticker", "ts"]).groupby("ticker").reference_price_usd.diff()
    rows = []
    for tk, g in d.sort_values(["ticker", "ts"]).groupby("ticker", sort=False):
        w = g[(g.seconds_until_close <= 300) & (g.seconds_until_close >= 20)]
        if len(w) < 8:
            continue
        f = w.iloc[0]
        side = "yes" if f["diff"] > 0 else "no"
        ask, bid = (f.yes_ask_usd, f.yes_bid_usd) if side == "yes" else (f.no_ask_usd, f.no_bid_usd)
        rows.append({
            "ticker": tk, "t": f.ts, "day": f.ts.date(),
            "flip": g.official_settlement_result.iloc[0] != side,
            "vol": w.step.std(), "rng": w.reference_price_usd.max() - w.reference_price_usd.min(),
            "cross": bool((np.sign(w["diff"]).diff().fillna(0) != 0).any()),
            "wide": bool((ask - bid) > WIDE_SPREAD),
        })
    return pd.DataFrame(rows)


def live_trades():
    o = pd.read_csv(ORDERS_CSV)
    o = o[(o.status == "settled") & o.entry_mode.isin(["momentum_early", "momentum_standard"])].copy()
    o["t"] = pd.to_datetime(o.intended_at, utc=True, format="ISO8601")
    o["day"] = o.t.dt.date
    o["loss"] = o.settlement_result == "lost"
    return o.sort_values("t")


def daily(save=True):
    """One row per UTC day: market stability metrics next to live loss rate and P&L."""
    m = market_table()
    s = m.groupby("day").agg(markets=("flip", "size"), flip=("flip", "mean"), vol=("vol", "median"), rng=("rng", "median"),
                             cross=("cross", "mean"), wide=("wide", "mean")).round(3)
    o = live_trades()
    s["live_trades"] = o.groupby("day").size()
    s["live_loss_rate"] = o.groupby("day").loss.mean().round(3)
    s["live_pnl"] = o.groupby("day").realized_pnl_usd.sum().round(2)
    if save:
        s.to_csv(OUT_ACTUAL / "market_stability_daily.csv")
    return s


def rolling(hours=6):
    """Last `hours` of market metrics and live results with alert flags (run it regularly on fresh data)."""
    m, o = market_table(), live_trades()
    end = max(m.t.max(), o.t.max())
    start = end - pd.Timedelta(hours=hours)
    mw, ow = m[m.t >= start], o[o.t >= start]
    consec = 0
    for v in o.loss.values[::-1]:
        if not v:
            break
        consec += 1
    r = pd.Series({
        "window_start_utc": start, "window_end_utc": end, "markets": len(mw),
        "flip_rate": round(mw.flip.mean(), 3) if len(mw) else np.nan,
        "wide_share": round(mw.wide.mean(), 3) if len(mw) else np.nan,
        "live_trades": len(ow), "live_losses": int(ow.loss.sum()), "live_pnl": round(ow.realized_pnl_usd.sum(), 2),
        "consecutive_losses": consec,
    })
    r["ALERT_flip_rate"] = bool(len(mw) >= 20 and r.flip_rate > ALERT_FLIP_RATE)
    r["ALERT_consecutive_losses"] = consec >= ALERT_CONSEC_LOSSES
    return r
