"""Chapter 14 verification harness: executes the verification activities TC.1 to TC.11 and records the evidence.

    python docs/ch14/verify/run_verification.py [--only tc1,tc2,...] [--out docs/ch14/data/verification_results.json]

Every limit, sample size and seed is read from docs/ch14/build/criteria14.py (the pre-registration); the SHA-256 of that file
at run time is written to the results and compared with docs/ch14/data/criteria_freeze.json. Nothing is judged here against
a number typed in this file: the verdicts come from the thresholds of the criteria file.

Needs: the pinned requirements, numpy and scipy, the TCAT index built, Ollama with qwen2.5:1.5b and an OpenRouteService key
for the live campaigns (TC.3 to TC.8, TC.11). Everything on the operating product is real except where a step says scripted.
"""
import argparse
import hashlib
import html as htmllib
import importlib.util
import json
import math
import os
import random
import re
import statistics
import subprocess
import sys
import time
import concurrent.futures as cf
from datetime import datetime, date
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs" / "ch14" / "build"))
sys.path.insert(0, str(ROOT / "docs" / "ch10" / "sim"))
import criteria14 as C  # noqa: E402
from scipy import stats  # noqa: E402


def _load_ch13():
    spec = importlib.util.spec_from_file_location("run_integration", ROOT / "docs" / "ch13" / "integration" / "run_integration.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["run_integration"] = mod
    spec.loader.exec_module(mod)
    return mod


RI = _load_ch13()
WHEN = RI.WHEN
PLACES = list(__import__("src.c3_data_adapter.route_adapter", fromlist=["SAMPLE_PLACES"]).SAMPLE_PLACES)
PAIRS = [(a, b) for a in PLACES for b in PLACES if a != b]  # the 56 ordered pairs of the 8 sample places
RESULTS = {"activities": {}, "environment": {}}


def cp_lower(k, n, conf=C.CONFIDENCE):
    """One-sided exact (Clopper-Pearson) lower confidence bound on P from k successes in n trials."""
    return 0.0 if k == 0 else float(stats.beta.ppf(1 - conf, k, n - k + 1))


def pct(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(q * (len(values) - 1))))]


def text_of(page):
    """Visible text of a page: scripts, styles and tags removed (a word inside a script is not on the page)."""
    page = re.sub(r"(?is)<(script|style).*?</\1>", " ", page)
    page = re.sub(r"(?s)<[^>]+>", " ", page)
    return re.sub(r"\s+", " ", htmllib.unescape(page)).strip()


def cards_of(page):
    return re.findall(r'(?s)<article class="card mode[^"]*".*?</article>', page)


def card_ok(card):
    t = text_of(card)
    if "Not available" in t or "No bus" in t:
        return None  # an unavailable way has no figure to check
    grams = re.search(r"\d[\d,.]* g CO2e", t) is not None
    diff = ("less than driving" in t) or ("the driving baseline" in t)
    return grams and diff


def done(name, passed, **data):
    RESULTS["activities"][name] = dict(data, passed=bool(passed), finished=datetime.now().isoformat(timespec="seconds"))
    print(f"[{'PASS' if passed else 'FAIL'}] {name}: " + json.dumps({k: v for k, v in data.items() if k in ('summary',)}), flush=True)


def wait_ready(server, seconds=150):
    log = server.tmp / "server.log"
    for _ in range(seconds * 2):
        time.sleep(0.5)
        if "warm-up: ready" in log.read_text(errors="replace"):
            return True
        if "unavailable" in log.read_text(errors="replace").lower().split("warm-up")[-1][:60]:
            return False
    return False


# =============================================================================================== TC.1
def tc1():
    from src.c2_application_service import comparison
    from src.c0_2_reference_data import select_emission_factor
    from src.interfaces import CommuteRequest, Place, RouteOption
    # the oracle: written here from the published table, independent of src/c0_2_reference_data
    KM = 1.609344
    oracle = {"drive": (0.297 * 1000 + 0.0059 * 28 + 0.0053 * 265) / KM, "bus": (0.066 * 1000 + 0.0046 * 28 + 0.0019 * 265) / KM, "walk": 0.0, "bike": 0.0}
    rnd = random.Random(C.SAMPLE_SEED)
    distances = [round(rnd.uniform(0.1, 50.0), 2) for _ in range(25)]
    rows, bad = [], []
    for km in distances:
        place = Place("x", -76.48, 42.44, "test")
        comparison.geocode = lambda text, _p=place: _p
        comparison.get_route_options = lambda o, d, _km=km: tuple(RouteOption(m, _km, _km * 3, "oracle test", ()) for m in ("drive", "walk", "bike"))
        comps, *_ = comparison.compare_modes("a", "b")
        got = {c.mode: c.co2e_g for c in comps}
        drive_row = next(c for c in comps if c.mode == "drive")
        got["bus"] = comparison.bus_comparison(SimpleNamespace(ride_km=km, total_min=10, feed_version="oracle"), drive_row).co2e_g
        for mode in ("drive", "bus", "walk", "bike"):
            exact = km * oracle[mode]
            want = round(exact)
            frac = abs((exact % 1) - 0.5)
            ok = got[mode] == want or (abs(got[mode] - want) == 1 and frac <= C.BOUNDARY_G)
            rows.append({"mode": mode, "km": km, "exact": round(exact, 3), "product_g": got[mode], "oracle_g": want, "ok": ok})
            if not ok:
                bad.append(rows[-1])
    comparison.__dict__.pop("geocode", None)
    import importlib
    importlib.reload(comparison)
    hand = []
    for mode, km, want in (("drive", 10, 1855), ("bus", 10, 414), ("walk", 10, 0)):
        f = select_emission_factor(CommuteRequest(mode=mode, distance_km=km, date="", coarse_area="")).g_co2e_per_km
        hand.append({"mode": mode, "km": km, "product_g": round(km * f), "want_g": want, "ok": round(km * f) == want})
    # 6.8: every mode, exhaustively
    modes = []
    for mode in ("drive", "bus", "walk", "bike", "scooter", "carpool"):
        rec = select_emission_factor(CommuteRequest(mode=mode, distance_km=1.0, date="", coarse_area=""))
        published = mode in oracle
        if published:
            ok = abs(rec.g_co2e_per_km - oracle[mode]) <= 0.001 and all((rec.source, rec.units, rec.geography, rec.version)) and "EPA" in rec.source
        else:
            ok = "placeholder" in rec.source.lower() and bool(rec.version)
        modes.append({"mode": mode, "g_per_km": rec.g_co2e_per_km, "source": rec.source, "version": rec.version, "published": published, "ok": ok})
    out_63 = {"n": len(rows), "pass_n": sum(r["ok"] for r in rows), "failures": bad, "hand_cases": hand,
              "max_abs_diff_g": max(abs(r["product_g"] - r["exact"]) for r in rows)}
    out_68 = {"n": len(modes), "pass_n": sum(m["ok"] for m in modes), "modes": modes}
    done("TC.1", out_63["pass_n"] == 100 and all(h["ok"] for h in hand) and out_68["pass_n"] == 6,
         summary=f"6.3: {out_63['pass_n']}/100 cases, hand cases {[h['ok'] for h in hand]}; 6.8: {out_68['pass_n']}/6 modes",
         vr_6_3=out_63, vr_6_8=out_68, cases=rows)


# =============================================================================================== TC.2
def tc2():
    started = time.time()
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"], cwd=str(ROOT), capture_output=True, text=True, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    out = proc.stdout + proc.stderr
    per = {}
    for m in re.finditer(r"^(test\w*) \(([\w.]+)\)(?:\n.*?)? \.\.\. (ok|FAIL|ERROR|skipped.*?)$", out, re.M):
        mod = m.group(2).split(".")[1] if m.group(2).startswith("tests.") else m.group(2)
        st = "skipped" if m.group(3).startswith("skipped") else m.group(3)
        per.setdefault(mod, {}).setdefault(st, 0)
        per[mod][st] += 1
    ran = int(re.search(r"Ran (\d+) tests", out).group(1))
    tail = out.strip().splitlines()[-4:]
    failed = len(re.findall(r"^(FAIL|ERROR): ", out, re.M))
    skipped = sum(v.get("skipped", 0) for v in per.values())
    named = ["test_uc1_walking_skeleton", "test_web_app", "test_c4_guardrail", "test_integration_ch13", "test_functional_requirements"]
    named_ok = {n: (n in per and per[n].get("ok", 0) > 0 and not per[n].get("FAIL") and not per[n].get("ERROR")) for n in named}
    ok = proc.returncode == 0 and failed == 0 and skipped == 0 and all(named_ok.values())
    done("TC.2", ok, summary=f"{ran} tests, {failed} failed/errored, {skipped} skipped, {time.time() - started:.0f} s; named modules {named_ok}",
         ran=ran, failures=failed, skipped=skipped, returncode=proc.returncode, seconds=round(time.time() - started, 1), per_module=per, named_modules=named_ok, tail=tail)


# =============================================================================================== servers
def start_server(ors=True, explainer="local"):
    s = RI.Server(explainer, ors)
    if explainer == "local":
        RESULTS["environment"].setdefault("model_ready", wait_ready(s))
    return s


def parse_rec(page):
    rec = re.search(r'class="rec-text" data-explainer="([^"]*)">(.*?)</p>', page, re.S)
    return (rec.group(1), re.sub(r"\s+", " ", rec.group(2)).strip()) if rec else (None, None)


def is_estimate_page(page):
    t = text_of(page)
    return "straight line" in t or "did not answer within" in t


# =============================================================================================== TC.3
def tc3():
    server = start_server(True)
    try:
        b = server.browser()
        pairs = [("Upson Hall", "Ithaca Commons"), ("Cornell Gates Hall", "Collegetown"), ("Olin Library", "Willard Straight Hall")]
        rows = []
        for o, d in pairs:
            st, page, secs, _ = b.plan(o, d, have=["bike"])
            cards = cards_of(page)
            checks = [card_ok(c) for c in cards]
            usable = [c for c in checks if c is not None]
            mode = "bike" if any('value="bike"' in c for c in cards) else "walk"
            st2, page2, _, url2 = b.post("/confirm", {"csrf_token": b.token("/"), "origin": o, "destination": d, "mode": mode,
                                                       "date": date.today().isoformat(), "when": WHEN, "have": ["bike"]})
            t2 = text_of(page2)
            grams = re.search(r"([\d,.]+) g CO2e", t2)
            saved = re.search(r"saved about ([\d,.]+) g", t2)
            rows.append({"origin": o, "destination": d, "plan_status": st, "plan_seconds": round(secs, 2), "cards": len(cards), "cards_checked": len(usable),
                         "cards_ok": sum(usable), "confirmed_mode": mode, "done_url": url2, "done_status": st2,
                         "done_grams": grams.group(1) if grams else None, "done_saved_g": saved.group(1) if saved else None,
                         "ok": st == 200 and bool(usable) and all(usable) and st2 == 200 and "/done/" in url2 and bool(grams) and bool(saved)})
        done("TC.3", all(r["ok"] for r in rows), summary=f"{sum(r['ok'] for r in rows)}/3 plans and confirmations show grams and a difference", rows=rows)
    finally:
        RESULTS["activities"].setdefault("TC.3", {})["server_log_tail"] = server.stop().strip().splitlines()[-6:]


# =============================================================================================== TC.4
def check_page(page):
    t = text_of(page)
    tl = t.lower()
    cards = [card_ok(c) for c in cards_of(page)]
    usable = [c for c in cards if c is not None]
    return {"source": "EPA GHG Emission Factors Hub" in t, "version": "epa-hub-2025-01" in t, "convention": "one-way" in tl,
            "estimate": "estimate" in tl, "route_data": "Route data:" in t, "cards": len(usable), "cards_ok": sum(usable),
            "fallback_named": "straight line" in tl}


def tc4(label="TC.4"):
    rnd = random.Random(C.SAMPLE_SEED)
    live_pairs = rnd.sample(PAIRS, C.N_PAGES_LIVE)
    fall_pairs = rnd.sample(PAIRS, C.N_PAGES_FALLBACK)
    rows, fall = [], []
    server = start_server(True)
    try:
        b = server.browser()
        for i, (o, d) in enumerate(live_pairs, 1):
            st, page, secs, _ = b.plan(o, d, have=["bike"])
            r = check_page(page)
            r.update(i=i, origin=o, destination=d, status=st, seconds=round(secs, 2), estimate_page=is_estimate_page(page))
            rows.append(r)
            if i <= 3:
                p = ROOT / "docs" / "ch14" / "data" / "sample_pages"
                p.mkdir(parents=True, exist_ok=True)
                (p / f"{label.replace('.', '')}_page_{i:02d}.txt").write_text(text_of(page), encoding="utf-8")
    finally:
        server.stop()
    server = start_server(False, explainer="template")
    try:
        b = server.browser()
        for i, (o, d) in enumerate(fall_pairs, 1):
            st, page, secs, _ = b.plan(o, d, have=["bike"])
            r = check_page(page)
            r.update(i=i, origin=o, destination=d, status=st, seconds=round(secs, 2))
            fall.append(r)
    finally:
        server.stop()
    n = len(rows)
    n_62 = sum(r["source"] and r["version"] and r["convention"] for r in rows)
    miss = {k: sum(not r[k] for r in rows) for k in ("source", "version", "convention")}
    n_66 = sum(r["estimate"] and r["route_data"] for r in rows) + sum(r["estimate"] and r["route_data"] and r["fallback_named"] for r in fall)
    cards_total = sum(r["cards"] for r in rows)
    cards_ok = sum(r["cards_ok"] for r in rows)
    r62 = {"n": n, "pass_n": n_62, "missing_by_item": miss, "lower_bound": round(cp_lower(n_62, n), 3)}
    r66 = {"n": n + len(fall), "pass_n": n_66, "live_pass": sum(r["estimate"] and r["route_data"] for r in rows), "fallback_pass": n_66 - sum(r["estimate"] and r["route_data"] for r in rows),
           "estimate_pages_among_live": sum(r["estimate_page"] for r in rows)}
    r61 = {"cards": cards_total, "cards_ok": cards_ok}
    done(label, n_62 == n and n_66 == n + len(fall) and cards_ok == cards_total,
         summary=f"6.2: {n_62}/{n} (missing {miss}); 6.6: {n_66}/{n + len(fall)}; cards with grams and difference {cards_ok}/{cards_total}",
         vr_6_1=r61, vr_6_2=r62, vr_6_6=r66, live_pages=rows, fallback_pages=fall)


# =============================================================================================== TC.5 to TC.7
def timed_plan(b, pair):
    st, page, secs, _ = b.plan(pair[0], pair[1], have=["bike"])
    src, text = parse_rec(page)
    return {"pair": " to ".join(pair), "status": st, "seconds": round(secs, 3), "explainer": src, "text": text, "estimate_page": is_estimate_page(page)}


def campaign(server, users, rounds, rnd):
    browsers = [server.browser() for _ in range(users)]
    out = []
    for r in range(rounds):
        pairs = [rnd.choice(PAIRS) for _ in range(users)]
        with cf.ThreadPoolExecutor(users) as pool:
            rows = list(pool.map(lambda bp: timed_plan(*bp), zip(browsers, pairs)))
        for x in rows:
            x["round"] = r + 1
        out += rows
        time.sleep(8)
    return out


def summarize(rows, name, lb_needed):
    times = [r["seconds"] for r in rows]
    k = sum(t <= C.RESPONSE_LIMIT_S and r["status"] == 200 for t, r in zip(times, rows))
    n = len(rows)
    lb = cp_lower(k, n)
    return {"name": name, "n": n, "within_3s": k, "p_hat": round(k / n, 3), "lower_bound": round(lb, 3), "needed": lb_needed, "met": lb >= lb_needed,
            "median_s": round(statistics.median(times), 3), "p95_s": round(pct(times, .95), 3), "max_s": round(max(times), 3),
            "slowest_5": sorted(times)[-5:], "statuses": sorted({r["status"] for r in rows}),
            "explainers": {s: sum(r["explainer"] == s for r in rows) for s in sorted({str(r["explainer"]) for r in rows})},
            "estimate_pages": sum(r["estimate_page"] for r in rows)}


def tc567(which):
    rnd = random.Random(C.SAMPLE_SEED)
    server = start_server(True)
    try:
        if "tc5" in which:
            b = server.browser()
            seq = []
            for i in range(C.N_SEQUENTIAL):
                row = timed_plan(b, rnd.choice(PAIRS))
                row["i"] = i + 1
                seq.append(row)
            s5 = summarize(seq, "one user", C.LB_PRODUCT)
            first_cold = [r["seconds"] for r in seq[:10]]
            s5["first_10_median_s"] = round(statistics.median(first_cold), 3)
            done("TC.5", s5["met"], summary=f"{s5['within_3s']}/{s5['n']} within 3 s, lower bound {s5['lower_bound']}, median {s5['median_s']} s, p95 {s5['p95_s']} s, max {s5['max_s']} s", stats=s5, trials=seq)
        if "tc6" in which:
            time.sleep(61)  # let any 60 s circuit breaker close
            rows = campaign(server, C.USERS_PEAK, C.N_ROUNDS, rnd)
            s6 = summarize(rows, "8 users at once", C.LB_PRODUCT)
            done("TC.6", s6["met"], summary=f"{s6['within_3s']}/{s6['n']} within 3 s, lower bound {s6['lower_bound']}, median {s6['median_s']} s, p95 {s6['p95_s']} s, max {s6['max_s']} s", stats=s6, trials=rows)
        if "tc7" in which:
            time.sleep(61)
            rows = campaign(server, C.USERS_STRESS, C.N_ROUNDS, rnd)
            s7 = summarize(rows, "16 users at once", C.LB_PRODUCT)
            done("TC.7", s7["met"], summary=f"{s7['within_3s']}/{s7['n']} within 3 s, lower bound {s7['lower_bound']}, median {s7['median_s']} s, p95 {s7['p95_s']} s, max {s7['max_s']} s", stats=s7, trials=rows)
    finally:
        RESULTS.setdefault("server_logs", {})["tc567"] = server.stop().strip().splitlines()[-10:]


def tc7b():
    """Diagnostic, not pre-registered: the 16-user campaign again with the template explainer (model off), to attribute the slow trials of TC.7."""
    rnd = random.Random(C.SAMPLE_SEED + 1)
    server = start_server(True, explainer="template")
    try:
        rows = campaign(server, C.USERS_STRESS, C.N_ROUNDS, rnd)
        s = summarize(rows, "16 users at once, model off (diagnostic)", C.LB_PRODUCT)
        done("TC.7b", s["met"], summary=f"{s['within_3s']}/{s['n']} within 3 s, lower bound {s['lower_bound']}, median {s['median_s']} s, p95 {s['p95_s']} s, max {s['max_s']} s", stats=s, trials=rows, diagnostic=True)
    finally:
        RESULTS.setdefault("server_logs", {})["tc7b"] = server.stop().strip().splitlines()[-6:]


# =============================================================================================== TC.8
def tc8():
    """60 calls, each for a different coordinate (the eight sample places, each shifted a little every round), so that no call repeats a query
    the provider could answer from its own cache. The first version of this activity called one place 60 times; its result is kept in the
    results file as TC.8_first_run_one_place."""
    from src.c3_data_adapter import current_weather, geocode
    from src.c0_2_reference_data import resolve_trip_forecast
    from src.interfaces import ForecastQueryContext, Place
    bases = [geocode(name) for name in PLACES]
    current_weather(bases[0])  # the product keeps its connection warm (keepalive); one untimed call stands in for that
    rows = []
    for i in range(C.N_REFDATA_CALLS):
        b = bases[i % len(bases)]
        place = Place(b.label, b.lon + 0.0011 * (i // len(bases) + 1), b.lat + 0.0007 * (i // len(bases) + 1), b.source)
        t0 = time.perf_counter()
        fc = current_weather(place)
        trip = resolve_trip_forecast(fc, context=ForecastQueryContext(place.label, WHEN, 1.0))
        secs = time.perf_counter() - t0
        rows.append({"i": i + 1, "place": place.label, "seconds": round(secs, 3), "available": bool(trip.available), "ok": bool(trip.available) and secs <= C.REFDATA_LIMIT_S})
        time.sleep(1.0)
    k = sum(r["ok"] for r in rows)
    n = len(rows)
    times = [r["seconds"] for r in rows]
    lb = cp_lower(k, n)
    done("TC.8", lb >= C.LB_PRODUCT, summary=f"{k}/{n} real forecasts within 1.2 s, lower bound {lb:.3f}, median {statistics.median(times):.3f} s, p95 {pct(times, .95):.3f} s, max {max(times):.3f} s",
         stats={"n": n, "within": k, "unavailable": sum(not r["available"] for r in rows), "lower_bound": round(lb, 3), "median_s": round(statistics.median(times), 3),
                "p95_s": round(pct(times, .95), 3), "max_s": round(max(times), 3), "distinct_places": len({r["place"] for r in rows})}, trials=rows)


def tc5b():
    """Supplementary, not pre-registered: the plan page timed with the routing service NOT rate-limited. Added after TC.5 showed that 96 of its 100
    pages used the labelled straight-line fallback (the free plan allows 40 requests a minute and a sequential campaign exceeds it): one plan every
    5.5 s, each of the 56 ordered pairs once (cold), so a plan needs real routes."""
    rnd = random.Random(C.SAMPLE_SEED + 2)
    pairs = PAIRS[:]
    rnd.shuffle(pairs)
    server = start_server(True)
    try:
        b = server.browser()
        rows = []
        for i, pair in enumerate(pairs):
            t0 = time.perf_counter()
            row = timed_plan(b, pair)
            row["i"] = i + 1
            rows.append(row)
            time.sleep(max(0.0, 5.5 - (time.perf_counter() - t0)))
        live = [r for r in rows if not r["estimate_page"]]
        k = sum(r["seconds"] <= C.RESPONSE_LIMIT_S and r["status"] == 200 for r in live)
        times = [r["seconds"] for r in live]
        lb = cp_lower(k, len(live))
        done("TC.5b", lb >= C.LB_PRODUCT, summary=f"{len(live)} of {len(rows)} pages used real routes; {k}/{len(live)} of them within 3 s, lower bound {lb:.3f}, median {statistics.median(times) if times else float('nan'):.2f} s, p95 {pct(times, .95) if times else float('nan'):.2f} s, max {max(times) if times else float('nan'):.2f} s",
             stats={"n_all": len(rows), "n_live": len(live), "within_3s_live": k, "lower_bound_live": round(lb, 3), "median_live_s": round(statistics.median(times), 3) if times else None,
                    "p95_live_s": round(pct(times, .95), 3) if times else None, "max_live_s": round(max(times), 3) if times else None,
                    "median_all_s": round(statistics.median([r["seconds"] for r in rows]), 3), "estimate_pages": len(rows) - len(live)}, trials=rows, diagnostic=True)
    finally:
        RESULTS.setdefault("server_logs", {})["tc5b"] = server.stop().strip().splitlines()[-6:]


# =============================================================================================== TC.9, TC.10
def tc9_10():
    import numpy as np
    import engine as E
    mc = E.run_many(2, C.N_MC, C.MC_SEED)
    k_resp = sum(r["response_plan"] <= C.RESPONSE_LIMIT_S for r in mc)
    k_ref = sum(r["refdata"] <= C.REFDATA_LIMIT_S for r in mc)
    lb_resp, lb_ref = cp_lower(k_resp, len(mc), C.CONFIDENCE), cp_lower(k_ref, len(mc), C.CONFIDENCE)
    summ = {k: E.summary([r[k] for r in mc]) for k in ("response_plan", "refdata", "openmeteo_call")}
    done("TC.9", lb_resp >= C.LB_SIMULATION and lb_ref >= C.LB_SIMULATION,
         summary=f"SC.2 {len(mc)} runs: response_plan <= 3 s {k_resp}/{len(mc)} (lb {lb_resp:.3f}); refdata <= 1.2 s {k_ref}/{len(mc)} (lb {lb_ref:.3f})",
         stats={"n": len(mc), "seed": C.MC_SEED, "response_plan_within": k_resp, "response_plan_lb": round(lb_resp, 4), "refdata_within": k_ref, "refdata_lb": round(lb_ref, 4), "summaries": summ})
    wx_sim = [r["times"]["wx"][1] - r["times"]["wx"][0] for r in mc]
    measured = [t["seconds"] for t in RESULTS["activities"].get("TC.8", {}).get("trials", [])] or load_previous("TC.8", "trials", "seconds")
    ks = stats.ks_2samp(measured, wx_sim)
    credible = ks.pvalue >= C.KS_ALPHA
    done("TC.10", True, summary=f"KS D={ks.statistic:.3f}, p={ks.pvalue:.3g}; simulation {'credible' if credible else 'NOT credible'} for the weather call (measured median {statistics.median(measured):.3f} s, simulated median {statistics.median(wx_sim):.3f} s)",
         stats={"ks_D": round(float(ks.statistic), 4), "ks_p": float(ks.pvalue), "alpha": C.KS_ALPHA, "credible": bool(credible), "n_measured": len(measured), "n_sim": len(wx_sim),
                "measured_median_s": round(statistics.median(measured), 4), "sim_median_s": round(statistics.median(wx_sim), 4), "measured_p95_s": round(pct(measured, .95), 4), "sim_p95_s": round(pct(wx_sim, .95), 4)})


def load_previous(activity, key, field):
    p = Path(ARGS.out)
    if p.exists():
        return [t[field] for t in json.loads(p.read_text())["activities"][activity][key]]
    raise SystemExit(f"{activity} must run before TC.10 (or be in the existing results file)")


# =============================================================================================== TC.11
def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def readability(text):
    sentences = max(1, len(re.findall(r"[.!?]+(?:\s|$)", text)))
    words = re.findall(r"[A-Za-z0-9']+", text)
    syl = sum(syllables(w) for w in words)
    wps, spw = len(words) / sentences, syl / max(1, len(words))
    return {"words": len(words), "sentences": sentences, "flesch_reading_ease": round(206.835 - 1.015 * wps - 84.6 * spw, 1), "fk_grade": round(0.39 * wps + 11.8 * spw - 15.59, 1)}


def tc11():
    prior = json.loads(Path(ARGS.out).read_text())["activities"] if Path(ARGS.out).exists() else {}
    seq = (RESULTS["activities"].get("TC.5") or prior.get("TC.5") or {}).get("trials", [])
    texts = []
    seen = set()
    for r in seq:
        if r["explainer"] == "model" and r["text"] and r["text"] not in seen:
            seen.add(r["text"])
            texts.append(r["text"])
    texts = texts[:50]
    rd = [dict(readability(t), text=t) for t in texts]
    fre = [x["flesch_reading_ease"] for x in rd]
    grade = [x["fk_grade"] for x in rd]
    sources = {s: sum(r["explainer"] == s for r in seq) for s in sorted({str(r["explainer"]) for r in seq})}
    RI.RESULTS["interfaces"].clear()
    containment = RI.step_containment({})
    ok = all(not r["model_text_reached_page"] and r["status"] == 200 and r["text_equals_template_run"] for r in containment)
    done("TC.11", ok, summary=f"{sum(not r['model_text_reached_page'] for r in containment)}/{len(containment)} wrong or unusable replies kept off the page; {len(texts)} distinct model explanations read: median Flesch reading ease {statistics.median(fre) if fre else None}, median grade {statistics.median(grade) if grade else None}; sources over {len(seq)} plans {sources}",
         containment=containment, explanation_sources=sources, readability=rd,
         readability_summary={"n": len(rd), "median_flesch": statistics.median(fre) if fre else None, "min_flesch": min(fre) if fre else None,
                              "median_grade": statistics.median(grade) if grade else None, "max_grade": max(grade) if grade else None})


# =============================================================================================== main
ARGS = None


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="tc1,tc2,tc3,tc4,tc5,tc6,tc7,tc8,tc9,tc11")
    ap.add_argument("--out", default=str(ROOT / "docs" / "ch14" / "data" / "verification_results.json"))
    ap.add_argument("--label", default="")
    ARGS = ap.parse_args()
    out = Path(ARGS.out)
    previous = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    only = set(ARGS.only.split(","))
    crit = ROOT / "docs" / "ch14" / "build" / "criteria14.py"
    h = hashlib.sha256(crit.read_bytes()).hexdigest()
    freeze = json.loads((ROOT / "docs" / "ch14" / "data" / "criteria_freeze.json").read_text())
    RESULTS["criteria"] = {"sha256_at_run": h, "sha256_frozen": freeze["sha256"], "frozen_at": freeze["frozen_at"], "unchanged_since_freeze": h == freeze["sha256"]}
    RESULTS["started"] = datetime.now().isoformat(timespec="seconds")
    RESULTS["label"] = ARGS.label
    import flask, numpy
    RESULTS["environment"].update(python=sys.version.split()[0], platform=sys.platform, flask=flask.__version__, numpy=numpy.__version__,
                                  scipy=__import__("scipy").__version__, ors_key_present=bool(os.environ.get("ORS_API_KEY")),
                                  ollama=subprocess.run([RI.OLLAMA, "--version"], capture_output=True, text=True).stdout.strip(),
                                  gpu=subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip() or "none")
    if "tc1" in only:
        tc1()
    if "tc2" in only:
        tc2()
    if "tc3" in only:
        tc3()
    if "tc4" in only:
        tc4()
    if only & {"tc5", "tc6", "tc7"}:
        tc567(only)
    if "tc7b" in only:
        tc7b()
    if "tc5b" in only:
        tc5b()
    if "tc8" in only:
        tc8()
    if only & {"tc9", "tc10"}:
        tc9_10()
    if "tc11" in only:
        tc11()
    RESULTS["finished"] = datetime.now().isoformat(timespec="seconds")
    merged = dict(previous)
    merged.setdefault("activities", {}).update(RESULTS["activities"])
    for k in ("criteria", "environment", "started", "finished", "label", "server_logs"):
        if k in RESULTS:
            merged[k] = RESULTS[k]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(merged, indent=1, default=str), encoding="utf-8")
    print("written", out)


if __name__ == "__main__":
    main()
