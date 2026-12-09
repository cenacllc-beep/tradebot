"""PROBE27 (2026-12-09, before PLAN27-29): check that each approved tool installs and runs as its documentation says, on
made-up data only. It reads no Kalshi price or result and no market outcome, so no test's data is touched.

  python research/probe27.py timesfm|chronos|kronos   TimesFM 2.5 (200M), Chronos-2, Kronos-small, one per call and
                                           each in its own virtual environment, on a seeded random walk:
                                           versions, model revisions, output shapes, P(last >= now) and seconds per
                                           forecast on the runner's CPU.
  python research/probe27.py ecmwf         ECMWF open data (data.ecmwf.int): which AIFS/IFS products exist for the latest
                                           00z run, how many past days the site keeps, and total precipitation decoded
                                           at one point (eccodes).
  python research/probe27.py indicators    pandas-ta: version, how many indicators and candlestick patterns, seconds for
                                           all of them on 1,000 made-up candles.
Results: research/results/probe27_<part>.json. Research only; never an order, never paper.db or live.db."""
import json, math, os, random, sys, time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")
UA = {"User-Agent": "tradebot-paper-research/1.0"}


def freeze():
    import subprocess
    try:
        return subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True, timeout=120).stdout.split()
    except Exception as ex:   # noqa: BLE001
        return ["pip freeze failed: %s" % type(ex).__name__]


def save(part, obj):
    os.makedirs(OUT, exist_ok=True)
    obj = dict(obj, probe="PROBE27", part=part, written=datetime.now(timezone.utc).isoformat(), pip_freeze=freeze())
    with open(os.path.join(OUT, "probe27_%s.json" % part), "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True, default=str)
    print(json.dumps(obj, indent=1, sort_keys=True, default=str)[:4000])


def walk(n=700, seed=27, s0=90000.0, sigma=0.0004):
    """A seeded geometric random walk of one-minute candles (made up): list of (open, high, low, close, volume)."""
    rng = random.Random(seed)
    out, p = [], s0
    for _ in range(n):
        o = p
        p = p * math.exp(rng.gauss(0.0, sigma))
        hi, lo = max(o, p) * (1 + abs(rng.gauss(0, sigma / 4))), min(o, p) * (1 - abs(rng.gauss(0, sigma / 4)))
        out.append((o, hi, lo, p, rng.uniform(5, 50)))
    return out


def prob_from_quantiles(levels, values, x):
    """P(value >= x) by linear interpolation of the quantile function (tails clipped to the end levels)."""
    pts = sorted(zip(values, levels))
    if x <= pts[0][0]:
        return 1.0 - pts[0][1]
    if x >= pts[-1][0]:
        return 1.0 - pts[-1][1]
    for (v0, l0), (v1, l1) in zip(pts, pts[1:]):
        if v0 <= x <= v1:
            lv = l0 if v1 == v0 else l0 + (l1 - l0) * (x - v0) / (v1 - v0)
            return 1.0 - lv
    return None


def _ver(name):
    try:
        from importlib.metadata import version
        return version(name)
    except Exception as ex:   # noqa: BLE001
        return "not installed (%s)" % type(ex).__name__


def _rev(repo):
    try:
        from huggingface_hub import HfApi
        return HfApi().model_info(repo).sha
    except Exception as ex:   # noqa: BLE001
        return "unknown (%s)" % type(ex).__name__


def forecasters(which, context=512, horizon=10, reps=20):
    """One model per call (each runs in its own virtual environment); saved as probe27_<which>.json."""
    import numpy as np
    data = walk(context + horizon + 5)
    closes = [c[3] for c in data[:context]]
    now = closes[-1]
    res = dict(context=context, horizon=horizon, reps=reps, versions={k: _ver(k) for k in (
        "torch", "timesfm", "chronos-forecasting", "huggingface_hub", "numpy", "pandas", "einops", "safetensors")}, models={})
    if which == "timesfm":
        _timesfm(res, np, closes, now, context, horizon, reps)
    elif which == "chronos":
        _chronos(res, closes, now, horizon, reps)
    elif which == "kronos":
        _kronos(res, data, now, context, horizon, reps)
    res["made_up_series_now"] = now
    save(which, res)


def _timesfm(res, np, closes, now, context, horizon, reps):
    # TimesFM 2.5 (google/timesfm-2.5-200m-pytorch): documented ForecastConfig + compile + forecast
    try:
        import timesfm
        t0 = time.time()
        m = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
        m.compile(timesfm.ForecastConfig(max_context=context, max_horizon=128, normalize_inputs=True,
                                         use_continuous_quantile_head=True, fix_quantile_crossing=True))
        m.forecast(horizon=horizon, inputs=[np.array(closes)])   # warm-up: the first call compiles
        load = time.time() - t0
        t0 = time.time()
        for _ in range(reps):
            point, q = m.forecast(horizon=horizon, inputs=[np.array(closes)])
        sec = (time.time() - t0) / reps
        last = q[0, horizon - 1, :]
        levels = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
        res["models"]["timesfm-2.5-200m"] = dict(ok=True, revision=_rev("google/timesfm-2.5-200m-pytorch"), load_s=round(load, 1),
                                                 sec_per_forecast=round(sec, 3), point_shape=list(point.shape),
                                                 quantile_shape=list(q.shape), last_quantiles=[float(v) for v in last],
                                                 p_up=prob_from_quantiles(levels, [float(v) for v in last[1:10]], now))
    except Exception as ex:   # noqa: BLE001
        res["models"]["timesfm-2.5-200m"] = dict(ok=False, error="%s: %s" % (type(ex).__name__, str(ex)[:300]))


def _chronos(res, closes, now, horizon, reps):
    """Chronos-2 (amazon/chronos-2): BaseChronosPipeline.from_pretrained + predict_quantiles."""
    try:
        import torch
        from chronos import BaseChronosPipeline
        t0 = time.time()
        pipe = BaseChronosPipeline.from_pretrained("amazon/chronos-2", device_map="cpu", torch_dtype=torch.float32)
        load = time.time() - t0
        levels = [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]
        t0 = time.time()
        for _ in range(reps):
            qs, mean = pipe.predict_quantiles([torch.tensor(closes, dtype=torch.float32)], prediction_length=horizon,
                                              quantile_levels=levels)
        sec = (time.time() - t0) / reps
        last = qs[0][0, horizon - 1, :].tolist()
        res["models"]["chronos-2"] = dict(ok=True, revision=_rev("amazon/chronos-2"), load_s=round(load, 1),
                                          sec_per_forecast=round(sec, 3), quantile_shape=list(qs[0].shape),
                                          last_quantiles=last, p_up=prob_from_quantiles(levels, last, now))
    except Exception as ex:   # noqa: BLE001
        res["models"]["chronos-2"] = dict(ok=False, error="%s: %s" % (type(ex).__name__, str(ex)[:300]))


def _kronos(res, data, now, context, horizon, reps):
    """Kronos-small (NeoQuasar/Kronos-small + Kronos-Tokenizer-base), the repository's own KronosPredictor (pinned commit)."""
    try:
        import pandas as pd
        kdir = os.environ.get("KRONOS_DIR", "kronos_src")
        sys.path.insert(0, kdir)
        from model import Kronos, KronosTokenizer, KronosPredictor
        t0 = time.time()
        tok = KronosTokenizer.from_pretrained("NeoQuasar/Kronos-Tokenizer-base")
        km = Kronos.from_pretrained("NeoQuasar/Kronos-small")
        pred = KronosPredictor(km, tok, device="cpu", max_context=512)
        load = time.time() - t0
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        ts = pd.Series(pd.date_range(start, periods=context + horizon, freq="1min"))
        df = pd.DataFrame(data[:context], columns=["open", "high", "low", "close", "volume"])
        samples = 20
        t0 = time.time()
        finals = []
        for _ in range(max(1, reps // 10)):
            for s in range(samples):
                out = pred.predict(df=df, x_timestamp=ts[:context], y_timestamp=ts[context:context + horizon].reset_index(drop=True),
                                   pred_len=horizon, T=1.0, top_p=0.9, sample_count=1, verbose=False)
                finals.append(float(out["close"].iloc[-1]))
        sec = (time.time() - t0) / max(1, reps // 10)
        res["models"]["kronos-small"] = dict(ok=True, revision=_rev("NeoQuasar/Kronos-small"),
                                             tokenizer_revision=_rev("NeoQuasar/Kronos-Tokenizer-base"),
                                             kronos_commit=os.environ.get("KRONOS_COMMIT"), load_s=round(load, 1),
                                             sec_per_20_paths=round(sec, 3), p_up=sum(f >= now for f in finals) / len(finals),
                                             final_close_range=[min(finals), max(finals)])
    except Exception as ex:   # noqa: BLE001
        res["models"]["kronos-small"] = dict(ok=False, error="%s: %s" % (type(ex).__name__, str(ex)[:300]))


def _get(url, rng=None, timeout=60):
    import urllib.request
    h = dict(UA)
    if rng:
        h["Range"] = "bytes=%d-%d" % rng
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
        return r.read()


def ecmwf(lat=40.78, lon=-73.97):
    """Which ECMWF open-data products exist (latest 00z), how far back the site keeps runs, and tp at one point."""
    base = "https://data.ecmwf.int/forecasts"
    today = datetime.now(timezone.utc).date()
    res = dict(base=base, point=[lat, lon], days_kept=[], products={})
    for back in range(0, 12):
        d = today - timedelta(days=back)
        url = "%s/%s/00z/" % (base, d.strftime("%Y%m%d"))
        try:
            _get(url, timeout=30)
            res["days_kept"].append(str(d))
        except Exception:   # noqa: BLE001
            pass
    if not res["days_kept"]:
        return save("ecmwf", dict(res, error="no run directory reachable"))
    for d in res["days_kept"][:3]:   # the newest day's 00z files may not be posted yet: fall back a day
        run = d.replace("-", "")
        _ecmwf_products(res, base, run, lat, lon)
        if any(v.get("ok") for v in res["products"].values()):
            break
        res["products"] = {}
    res["versions"] = {k: _ver(k) for k in ("eccodes", "numpy")}
    save("ecmwf", res)


def _ecmwf_products(res, base, run, lat, lon):
    for model, stream, typ in (("aifs-single", "oper", "fc"), ("aifs-ens", "enfo", "ef"), ("ifs", "enfo", "ef"),
                               ("ifs", "oper", "fc")):
        stem = "%s/%s/00z/%s/0p25/%s/%s000000-24h-%s-%s" % (base, run, model, stream, run, stream, typ)
        try:
            idx = _get(stem + ".index", timeout=60).decode("utf-8", "replace").splitlines()
            recs = [json.loads(x) for x in idx if x.strip()]
            tp = [r for r in recs if r.get("param") == "tp"]
            info = dict(ok=True, index_lines=len(recs), tp_fields=len(tp),
                        tp_example={k: tp[0].get(k) for k in ("param", "step", "number", "levtype", "_offset", "_length")} if tp else None)
            if tp:
                import eccodes
                raw = _get(stem + ".grib2", rng=(tp[0]["_offset"], tp[0]["_offset"] + tp[0]["_length"] - 1), timeout=120)
                gid = eccodes.codes_new_from_message(raw)
                near = eccodes.codes_grib_find_nearest(gid, lat, lon)[0]
                info["tp_at_point_m"] = near["value"]
                info["grid_point"] = [near["lat"], near["lon"]]
                eccodes.codes_release(gid)
            res["products"]["%s/%s" % (model, stream)] = info
        except Exception as ex:   # noqa: BLE001
            res["products"]["%s/%s" % (model, stream)] = dict(ok=False, error="%s: %s" % (type(ex).__name__, str(ex)[:200]))
    res["run"] = run


def indicators(n=2000):
    """pandas-ta on a made-up walk: the full study with lookahead=False, a truncation test (each column's value at minute
    k on the full frame must equal its value on the frame cut at k; columns that differ look ahead and are dropped), and
    a class per column (PLAN29 section 2): "level" (in price units: median |x / close - 1| under 0.2), "state" (at most 5
    distinct values), else "continuous". Writes the frozen column list for PLAN29."""
    res = dict(version=_ver("pandas_ta"), pandas=_ver("pandas"), numpy=_ver("numpy"), talib=_ver("TA-Lib"))
    try:
        import pandas as pd
        import numpy as np
        import pandas_ta as ta
        df = pd.DataFrame(walk(n), columns=["open", "high", "low", "close", "volume"])
        df.index = pd.date_range("2026-01-01", periods=n, freq="1min")

        def study(frame):
            out = frame.copy()
            out.ta.study("all", lookahead=False, verbose=False)
            return out.drop(columns=["open", "high", "low", "close", "volume"])

        t0 = time.time()
        full = study(df)
        res["all_seconds"] = round(time.time() - t0, 2)
        cols = list(full.columns)
        leaks = set()
        for k in (900, 1300, 1700, n - 1):
            cut = study(df.iloc[:k + 1])
            for c in cols:
                a = full[c].iloc[k]
                b = cut[c].iloc[k] if c in cut.columns else float("nan")
                fa, fb = pd.notna(a) and np.isfinite(float(a)), pd.notna(b) and np.isfinite(float(b))
                if fa != fb or (fa and abs(float(a) - float(b)) > 1e-9 * max(1.0, abs(float(a)))):
                    leaks.add(c)
        classes = {}
        for c in cols:
            if c in leaks:
                continue
            v = full[c].replace([np.inf, -np.inf], np.nan).dropna()
            if len(v) < 200:
                classes[c] = "too_sparse"
                continue
            if v.nunique() <= 5:
                classes[c] = "state"
            elif float((v / df.loc[v.index, "close"] - 1).abs().median()) < 0.2:
                classes[c] = "level"
            else:
                classes[c] = "continuous"
        res["columns_made"] = len(cols)
        res["lookahead_dropped"] = sorted(leaks)
        res["classes"] = classes
        res["counts"] = {k: sum(1 for v in classes.values() if v == k) for k in ("level", "state", "continuous", "too_sparse")}
        res["candle_columns_made"] = sum(1 for c in cols if str(c).upper().startswith("CDL"))
    except Exception as ex:   # noqa: BLE001
        res["error"] = "%s: %s" % (type(ex).__name__, str(ex)[:300])
    save("indicators", res)


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else ""
    if part in ("timesfm", "chronos", "kronos"):
        forecasters(part)
    else:
        {"ecmwf": ecmwf, "indicators": indicators}.get(part, lambda: print(__doc__))()
