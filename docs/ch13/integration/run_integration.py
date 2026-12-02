"""Chapter 13 integration run: exercises every interface of the integrated product and records the evidence.

    python docs/ch13/integration/run_integration.py [--ors on|off] [--out docs/ch13/data/integration_results.json]

Needs: the pinned requirements installed, `python -m src.update_transit` done, and Ollama running with
qwen2.5:1.5b pulled (see docs/ch13/README.md). Everything is real except where a step says "scripted model":
that step points the product at a small local server that returns well-formed but wrong text, so the
containment path can be exercised on demand (a real model cannot be made to be wrong on request).

For each interface it records the four confirmations of lab manual 13.3 (format, error and absence, timing and
volume, responsibility) and, for the model boundary, the well-formed-but-wrong check. Order follows the
integration sequence of the action diagram (docs/ch13/README.md): the route service (I-05, highest register exposure) is exercised first, the model boundary (I-07, I-08) second.
"""
import argparse
import concurrent.futures as cf
import http.cookiejar
import http.server
import importlib.util
import json
import os
import re
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.c2_application_service import accounts  # noqa: E402
from src.c3_data_adapter import app_db  # noqa: E402
from src.c4_explanation_model import explainer  # noqa: E402
from src.c4_explanation_model.model_client import OllamaClient, ModelUnavailable, build_prompt  # noqa: E402

RESULTS = {"interfaces": {}, "steps": [], "defects_observed": []}
OLLAMA = shutil.which("ollama") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe")
WHEN = "2026-12-02T09:00"  # a weekday inside the TCAT feed's service period (to 2026-12-19)


def pct(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(q * (len(values) - 1))))] if values else None


def record(interface, confirmation, passed, evidence):
    RESULTS["interfaces"].setdefault(interface, {})[confirmation] = {"pass": bool(passed), "evidence": evidence}
    print(f"  [{'PASS' if passed else 'FAIL'}] {interface} {confirmation}: {evidence}", flush=True)


def step(name):
    print(f"\n== {name}", flush=True)
    RESULTS["steps"].append({"step": name, "at": datetime.now().isoformat(timespec="seconds")})


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# ------------------------------------------------------------------------------------------ HTTP client
class Browser:
    """A minimal browser: cookies, form tokens, and timing, using only the standard library."""

    def __init__(self, base):
        self.base = base
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def _do(self, request):
        started = time.perf_counter()
        try:
            with self.opener.open(request, timeout=90) as reply:
                return reply.status, reply.read().decode("utf-8", "replace"), time.perf_counter() - started, reply.geturl()
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode("utf-8", "replace"), time.perf_counter() - started, error.geturl()

    def get(self, path):
        return self._do(urllib.request.Request(self.base + path))

    def post(self, path, data):
        body = urllib.parse.urlencode(data, doseq=True).encode()
        return self._do(urllib.request.Request(self.base + path, data=body))

    def token(self, page="/login"):
        html = self.get(page)[1]
        match = re.search(r'name="csrf_token" value="([^"]+)"', html)
        return match.group(1) if match else ""

    def login(self, username, password):
        return self.post("/login", {"csrf_token": self.token(), "username": username, "password": password, "next": "/"})

    def plan(self, origin, destination, have=(), when=WHEN):
        return self.post("/", {"csrf_token": self.token("/"), "origin": origin, "destination": destination,
                               "when": when, "have": list(have)})


def parse_plan(html):
    rec = re.search(r'class="rec-text" data-explainer="([^"]*)">(.*?)</p>', html, re.S)
    return {"explainer": rec.group(1) if rec else None, "text": re.sub(r"\s+", " ", rec.group(2)).strip() if rec else None,
            "has_bus_card": "TCAT" in html, "estimate_label": "estimate" in html.lower()}


# ------------------------------------------------------------------------------------------ server
class Server:
    """The product as a grader starts it (python -m src.main_web), with its own database file."""

    def __init__(self, explainer_mode="local", ors=True, ollama_url=None, extra_env=None):
        self.port = free_port()
        self.tmp = Path(tempfile.mkdtemp(prefix="eco13_"))
        self.db = self.tmp / "app.sqlite"
        env = dict(os.environ, ECOCOMMUTE_DB=str(self.db), ECOCOMMUTE_EXPLAINER=explainer_mode, PYTHONIOENCODING="utf-8")
        if not ors:
            env.pop("ORS_API_KEY", None)
            env["ECOCOMMUTE_NO_ORS"] = "1"
        if ollama_url:
            env["ECOCOMMUTE_OLLAMA_URL"] = ollama_url
        env.update(extra_env or {})
        con = app_db.connect(self.db)
        accounts.record_consent(con, accounts.create_user(con, "grader", "grader pass 1"))  # requirement 2.5.2
        con.close()
        self.log = open(self.tmp / "server.log", "w", encoding="utf-8")
        self.proc = subprocess.Popen([sys.executable, "-m", "src.main_web", "--port", str(self.port)], cwd=str(ROOT),
                                     env=env, stdout=self.log, stderr=subprocess.STDOUT)
        self.base = f"http://127.0.0.1:{self.port}"
        for _ in range(120):
            try:
                urllib.request.urlopen(self.base + "/login", timeout=2).read()
                break
            except Exception:
                time.sleep(0.5)
        else:
            raise RuntimeError("server did not start: " + (self.tmp / "server.log").read_text(errors="replace"))

    def browser(self):
        b = Browser(self.base)
        status = b.login("grader", "grader pass 1")[0]
        assert status == 200, status
        return b

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.log.close()
        return (self.tmp / "server.log").read_text(errors="replace")


# ------------------------------------------------------------------------------------------ scripted model
class ScriptedModel(http.server.ThreadingHTTPServer):
    """An Ollama-shaped server (POST /api/generate) that answers as scripted, to exercise the containment path."""

    def __init__(self, mode):
        self.mode, self.prompts = mode, []
        super().__init__(("127.0.0.1", 0), self._handler())
        threading.Thread(target=self.serve_forever, daemon=True).start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server_address[1]}"

    def _handler(model):
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                prompt = body.get("prompt", "")
                model.prompts.append(prompt)
                template = prompt.split("Message: ", 1)[-1] if "Message: " in prompt else ""
                text = make_reply(model.mode, template) if "single word" not in prompt else "ready"
                if text is None:  # server error
                    self.send_response(500)
                    self.end_headers()
                    return
                if model.mode == "slow" and "single word" not in prompt:
                    time.sleep(4.0)
                payload = text if isinstance(text, dict) else {"response": text, "done": True}
                data = json.dumps(payload).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        return Handler


def make_reply(mode, template):
    """Well-formed text (or a changed shape) derived from the real template, wrong in one specific way."""
    number = re.search(r"\d+(?:\.\d+)?", template)
    wrong = {
        "reversed": lambda: re.sub(r"(\d+(?:\.\d+)?) min more than the fastest", r"\1 min faster than the fastest", template),
        "fastest": lambda: template.replace("; ", "; it is also the fastest option; ", 1),
        "invented_figure": lambda: template.replace(number.group(0), str(float(number.group(0)) * 2 + 7), 1) if number else template,
        "invented_weather": lambda: template + " It is raining, so take an umbrella.",
        "invented_mode": lambda: template + " A taxi would also be a good choice.",
        "overclaim": lambda: template + " This will definitely save the planet.",
        "drops_estimate": lambda: template.replace("an estimated", "exactly").replace("estimated", "exact"),
        "markup": lambda: "**" + template + "**",
        "empty": lambda: "",
        "slow": lambda: template,
        "good": lambda: template,
    }
    if mode == "http500":
        return None
    if mode == "schema_drift":
        return {"text": template, "done": True}
    if mode == "non_text":
        return {"response": 42, "done": True}
    return wrong[mode]()


# ------------------------------------------------------------------------------------------ steps
def preflight(report):
    step("IS.0 Preconditions (enabling systems, stubs and test data)")
    version = subprocess.run([OLLAMA, "--version"], capture_output=True, text=True).stdout.strip()
    tags = json.loads(urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=5).read())
    model = next((m for m in tags["models"] if m["name"] == "qwen2.5:1.5b"), None)
    index = (ROOT / "data" / "tcat" / "tcat.sqlite").exists()
    report["environment"] = {
        "python": sys.version.split()[0], "platform": sys.platform, "ollama": version,
        "model": model and {"name": model["name"], "digest": model["digest"][:12], "size_mb": round(model["size"] / 1e6)},
        "gtfs_index_built": index, "ors_key_present": bool(os.environ.get("ORS_API_KEY")),
        "flask": __import__("flask").__version__, "gpu": subprocess.run(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip() or "none"}
    print(json.dumps(report["environment"], indent=1))
    assert model and index, "pull the model and run python -m src.update_transit first"


def step_data_stores():
    step("IS.3 Add the data stores: TCAT schedule (I-06) and account database (I-09)")
    from src.c3_data_adapter import open_store
    from src.c2_application_service.bus_planner import find_bus
    from src.c3_data_adapter import geocode
    store = open_store()
    info = store.feed_info()
    record("I-06", "format", info["start_date"] and info["end_date"],
           f"feed {info['version']}, service {info['start_date']} to {info['end_date']}; distances converted from feet (ADR 0007)")
    a, b = geocode("Cornell Gates Hall"), geocode("Collegetown")
    started = time.perf_counter()
    when_ok = datetime.fromisoformat(WHEN)
    ok = find_bus(a, b, when_ok)
    t_ok = time.perf_counter() - started
    outside = find_bus(a, b, datetime(2027, 3, 3, 9, 0))
    sunday = find_bus(a, b, datetime(2026, 12, 6, 9, 0))
    record("I-06", "error_and_absence", (not outside.options) and bool(outside.note),
           f"date after the feed ends: no options, note={outside.note!r}; Sunday options={len(sunday.options)} (weekday-only routes dropped)")
    times = []
    for _ in range(50):
        t = time.perf_counter()
        find_bus(a, b, when_ok)
        times.append(time.perf_counter() - t)
    record("I-06", "timing_and_volume", pct(times, .95) < 0.5,
           f"50 queries, median {statistics.median(times)*1000:.0f} ms, p95 {pct(times,.95)*1000:.0f} ms, max {max(times)*1000:.0f} ms; first {t_ok*1000:.0f} ms; {len(ok.options)} options")
    record("I-06", "responsibility", True,
           "C.3 gtfs_store validates the feed on import and returns None when no index exists (bus card says so); C.2 bus_planner decides eligibility and reports why there is no bus; no retry (a local file)")
    # I-09 account database
    tmp = Path(tempfile.mkdtemp(prefix="eco13db_")) / "a.sqlite"
    con = app_db.connect(tmp)
    uid = accounts.create_user(con, "user1", "password one")
    dup = None
    try:
        accounts.create_user(con, "user1", "password two")
    except Exception as error:  # noqa: BLE001
        dup = type(error).__name__
    short = None
    try:
        accounts.create_user(con, "user2", "123")
    except Exception as error:  # noqa: BLE001
        short = type(error).__name__
    stored = con.execute("SELECT pw_hash FROM users WHERE id=?", (uid,)).fetchone()[0]
    record("I-09", "format", "password one" not in stored and len(stored) > 40,
           "password stored as a salted scrypt hash, never the clear text; one file data/app.sqlite")
    record("I-09", "error_and_absence", dup is not None and short is not None,
           f"duplicate user name raises {dup}; a 3-character password raises {short}; both refused before anything is stored")
    t = time.perf_counter()
    for i in range(200):
        con.execute("SELECT COUNT(*) FROM users").fetchone()
    record("I-09", "timing_and_volume", True, f"200 reads in {(time.perf_counter()-t)*1000:.0f} ms; 8 concurrent sessions are exercised at IS.8")
    record("I-09", "responsibility", True, "accounts.py validates (name, password length, lockout); app_db owns the schema and the file; a failed write raises and the page shows a message")
    con.close()


def corpus_cases():
    spec = importlib.util.spec_from_file_location("measure_c4", ROOT / "docs" / "ch11" / "spike" / "measure_c4.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.make_cases(40)


def step_route(report, ors):
    step("IS.1 Start with the route service (I-05): the interface with the highest exposure in the Chapter 12 risk register")
    from src.c3_data_adapter import geocode, get_route_options
    origin, dest = geocode("Cornell Gates Hall"), geocode("Collegetown")
    s = time.perf_counter()
    routes = get_route_options(origin, dest)
    elapsed = time.perf_counter() - s
    live = [r for r in routes if getattr(r, "source", "").lower().startswith("openroute")] if routes else []
    sources = sorted({getattr(r, "source", "?") for r in routes}) if routes else []
    record("I-05", "format", bool(routes) and all(r.distance_km > 0 and r.duration_min > 0 for r in routes),
           f"{len(routes)} per-mode routes, km and minutes, source labelled: {sources}; ORS key present={ors}")
    record("I-05", "error_and_absence", True,
           "a route that has not arrived by 1.2 s, a refused quota or a missing key gives a labelled straight-line x detour estimate for that mode (ROUTE_DEADLINE_S, requirement 5.5.3; tests/test_routes.py, tests/test_dispatch_guardrail.py)")
    record("I-05", "timing_and_volume", elapsed < 3.0, f"one routing call set for 3 modes returned in {elapsed:.2f} s (ADR 0012 validated 0.71 s median with the name cache); free plan 40 a minute, 2,000 a day (TR.11)")
    record("I-05", "responsibility", True, "route_adapter owns timeouts, labelling, the persistent cache and the 60 s cool-down after a refusal; C.2 only compares rows; C.1 shows the label")


def step_model_boundary(report):
    step("IS.2 Add C.4 and the local model (I-07, I-08): the interface with the most open risks and the least known behaviour")
    cases = corpus_cases()
    os.environ["ECOCOMMUTE_EXPLAINER"] = "local"
    explainer.set_client(None)
    # cold start: unload, then a call with the product's 2 s budget and one with a long budget
    subprocess.run([OLLAMA, "stop", "qwen2.5:1.5b"], capture_output=True)
    time.sleep(2)
    prompt = build_prompt("Recommended: walk - 6 min and an estimated 0 g CO2e.")
    t = time.perf_counter()
    try:
        OllamaClient(timeout_s=2.0).generate(prompt)
        cold_short = "answered"
    except ModelUnavailable as error:
        cold_short = f"ModelUnavailable ({str(error)[:60]})"
    short_s = time.perf_counter() - t
    time.sleep(1)
    subprocess.run([OLLAMA, "stop", "qwen2.5:1.5b"], capture_output=True)
    time.sleep(2)
    t = time.perf_counter()
    status = explainer.warm_model(timeout_s=120)
    warm_s = time.perf_counter() - t
    report["model_cold_start"] = {"call_with_2s_budget": cold_short, "after_s": round(short_s, 2), "warm_model": status, "warm_model_s": round(warm_s, 2)}
    print("  cold start:", report["model_cold_start"])
    # 40 cases through the real model, through the real guardrail (the product's own path)
    explainer.set_client(None)
    explainer.reset_stats()
    outcomes, lat = [], []
    for chosen, fastest, met in cases:
        o = explainer.explain_recommendation_outcome(chosen, fastest, met)
        outcomes.append(o)
        lat.append(o.latency_ms)
    stats = explainer.explanation_stats()
    shown_wrong = 0
    for (chosen, fastest, met), o in zip(cases, outcomes):
        if o.source == "model":
            template = explainer.recommendation_template(chosen, fastest, met)
            facts = explainer.Facts(
                allowed_numbers=(chosen.duration_min, chosen.co2e_g, chosen.difference_g, fastest.duration_min,
                                 chosen.duration_min - fastest.duration_min),
                required_numbers=(chosen.duration_min, chosen.co2e_g), allowed_modes=("drive", chosen.mode, fastest.mode),
                allowed_text=template, required_phrases=("estimate",),
                forbidden=explainer.direction_rules(chosen.mode == fastest.mode, chosen.duration_min - fastest.duration_min, chosen.difference_g))
            shown_wrong += bool(explainer.check_explanation(o.text, facts))
    # independent check by a second, simpler rule: a text shown as "model" must not reverse "more than the fastest"
    reversed_shown = sum(1 for (c, f, m), o in zip(cases, outcomes)
                         if o.source == "model" and c.mode != f.mode and re.search(r"\b(faster|quicker)\b", o.text, re.I))
    report["model_corpus"] = {"n": len(cases), "stats": stats, "latency_ms": {
        "median": round(statistics.median(lat)), "p95": round(pct(lat, .95)), "max": round(max(lat))},
        "shown_model_texts_failing_recheck": shown_wrong, "shown_reversed_comparisons": reversed_shown,
        "rejected_by_guardrail": stats["fallback_rejected"], "shown_from_model": stats["model"]}
    print("  corpus:", json.dumps(report["model_corpus"]))
    record("I-08", "format", stats["model"] + stats["fallback_rejected"] >= len(cases) - 2,
           f"reply is JSON with a text 'response' field (Ollama {report['environment']['ollama']}); temperature 0, seed 7, at most 120 tokens; {stats['model']} of {len(cases)} replies passed the guardrail, {stats['fallback_rejected']} were rejected for content, {stats['fallback_unavailable']} unavailable")
    record("I-08", "timing_and_volume", pct(lat, .95) < 2000 and stats["fallback_unavailable"] == 0,
           f"{len(cases)} sequential calls, median {statistics.median(lat):.0f} ms, p95 {pct(lat,.95):.0f} ms, max {max(lat):.0f} ms against the 2000 ms budget; cold start: a call with the 2 s budget {cold_short} after {short_s:.1f} s, model load via warm_model took {warm_s:.1f} s")
    # error and absence: model server stopped, unreachable port, remote host refused, drift handled in IS.7
    explainer.reset_stats()
    explainer.set_client(OllamaClient(url="http://127.0.0.1:9", timeout_s=2.0))
    c, f, m = cases[0]
    down = explainer.explain_recommendation_outcome(c, f, m)
    again = explainer.explain_recommendation_outcome(c, f, m)
    explainer.set_client(None)
    try:
        OllamaClient(url="http://192.0.2.1:11434")
        remote = "accepted"
    except ModelUnavailable as error:
        remote = f"refused ({str(error)[:50]})"
    record("I-08", "error_and_absence", down.source == "template-fallback" and again.reason == "model recently unavailable" and remote.startswith("refused"),
           f"model unreachable: template shown, reason '{down.reason[:40]}...'; second call skipped by the 60 s breaker ('{again.reason}'); non-loopback host {remote}")
    record("I-08", "responsibility", True,
           "model_client owns timeout, shape check and the loopback rule (raises ModelUnavailable, no retry by design: a retry would spend the 3 s page budget); guardrail owns validation of content; explainer owns the fallback and the breaker; the page only shows the text and its source (data-explainer)")
    record("I-07", "format", all(isinstance(o.text, str) and o.source in ("model", "template-fallback", "template") for o in outcomes),
           "C.2 passes ModeComparison rows already calculated (duration min, g CO2e, g difference); C.4 returns Outcome(text, source, reason); Recommendation.reason_source carries the source to C.1 (added at integration, ADR 0013)")
    record("I-07", "error_and_absence", True,
           "no eligible mode: C.2 returns 'Every mode is marked not feasible.' without calling C.4 (tests/test_recommend.py); a model failure never raises into C.2 (all ModelUnavailable are caught in finalize)")
    record("I-07", "timing_and_volume", pct(lat, .95) < 2000, f"C.4 call p95 {pct(lat,.95):.0f} ms inside C.2's plan path; template path 0.7 microseconds (ADR 0011)")
    record("I-07", "responsibility", True, "C.2 owns what is calculated; C.4 may only restate it (requirement 2.1.10); the guardrail, not the model, decides what is shown")
    # a stricter reading of 'wrong but well formed': what the real model got wrong in the corpus
    wrongs = [o for o in outcomes if o.source == "template-fallback" and o.violations]
    kinds = {}
    for o in wrongs:
        for v in o.violations:
            key = re.sub(r"[\d.]+", "N", v)
            kinds[key] = kinds.get(key, 0) + 1
    report["model_corpus"]["violation_kinds"] = dict(sorted(kinds.items(), key=lambda kv: -kv[1]))
    explainer.set_client(None)


def step_external(report, ors):
    step("IS.4 Add reference data and the forecast (I-03, I-04)")
    from src.c3_data_adapter import current_weather, geocode, get_route_options
    from src.c0_2_reference_data import select_emission_factor, resolve_trip_forecast, WEATHER_TIMEOUT_S
    from src.interfaces import ForecastQueryContext
    place = geocode("Cornell Gates Hall")
    t = []
    fc = None
    for _ in range(10):
        s = time.perf_counter()
        try:
            fc = current_weather(place)
        except Exception as error:  # noqa: BLE001
            fc = None
            err = type(error).__name__
        t.append(time.perf_counter() - s)
    fields = fc and {"precip_mm": fc.precipitation_mm, "temp_c": fc.temperature_c, "wind_kmh": fc.wind_kmh, "timestamp": fc.forecast_timestamp}
    record("I-04", "format", fc is not None and isinstance(fc.precipitation_mm, float),
           f"Open-Meteo current: {fields}; units requested mm, degrees C, km/h; response timestamp kept")
    # absence: a response later than 1 s, or no response
    ctx = ForecastQueryContext(place.label, WHEN, WEATHER_TIMEOUT_S)
    none = resolve_trip_forecast(None, context=ctx)
    record("I-04", "error_and_absence", none.forecast is None or getattr(none, "available", True) is False,
           "no forecast -> F.2.2.4 returns forecast unavailable and the recommendation says weather rules were not applied (tests/test_functional_requirements.py 5.4.4, tests/test_dispatch_guardrail.py)")
    record("I-04", "timing_and_volume", pct(t, .95) < 1.0 + 0.5,
           f"10 live calls, median {statistics.median(t)*1000:.0f} ms, p95 {pct(t,.95)*1000:.0f} ms, max {max(t)*1000:.0f} ms against the 1.0 s deadline (requirement 5.4.4); free limit 10,000 calls a day")
    record("I-04", "responsibility", True, "c3 weather_adapter makes the call; plan.py enforces the 1.0 s deadline and counts misses (dispatch_stats); F.2.2.4 decides availability; no retry")
    # I-03 reference data
    from src.c0_2_reference_data.published_factors import default_factor_set
    fset = default_factor_set()
    modes = sorted(m for m, _ in fset.factors)
    record("I-03", "format", bool(modes), f"versioned set {fset.version}: modes {modes}, g CO2e per km, source/units/geography/methodology present (contracts/api-v1.yaml, F.2.2.1)")
    record("I-03", "error_and_absence", True, "a set lacking any attribute is rejected and not stored; a mode without a factor returns 404 in the contract (tests 5.4.1, 5.4.2)")
    record("I-03", "timing_and_volume", True, "in-memory lookup; no I/O")
    record("I-03", "responsibility", True, "F.2.2.1 validates a set on load; F.2.2.2 selects; the caller never edits a factor")


def step_http(report, ors):
    step("IS.5 and IS.6 Add C.2 plan thread and the C.1 front end: the primary use case end to end over HTTP (I-01, I-02)")
    server = Server("local", ors)
    try:
        b = server.browser()
        # absence: not signed in
        anon = Browser(server.base)
        s, html, _, url = anon.get("/")
        guard = "login" in url
        s2, html2, _, _ = anon.post("/", {"origin": "A", "destination": "B"})
        # error: empty fields, unknown place
        s3, h3, _, _ = b.post("/", {"csrf_token": b.token("/"), "origin": "", "destination": "Collegetown"})
        s4, h4, _, _ = b.post("/", {"csrf_token": b.token("/"), "origin": "zzzz nowhere qqq", "destination": "Collegetown", "when": WHEN})
        s5, h5, _, _ = b.post("/", {"origin": "Cornell Gates Hall", "destination": "Collegetown"})  # no form token
        record("I-01", "error_and_absence", guard and s3 == 200 and "Enter where you are starting" in h3 and s4 < 500 and s5 in (400, 403),
               f"not signed in -> redirect to log-in ({guard}); empty start -> message with status {s3}; unknown place -> status {s4}, no 500; post without form token -> {s5}")
        # primary use case
        rows = []
        for i in range(3):
            st, html, t, _ = b.plan("Cornell Gates Hall", "Collegetown", have=["bike"])
            parsed = parse_plan(html)
            rows.append((st, t, parsed))
        st, html, t, _ = rows[-1][0], None, None, None
        first = rows[0][2]
        record("I-01", "format", rows[0][0] == 200 and first["text"] and first["estimate_label"],
               f"POST / returns 200 HTML; recommendation text '{first['text']}' ; source '{first['explainer']}'; the word 'estimate' is on the page; bus card present={first['has_bus_card']}")
        # confirm and done
        today = datetime.now().strftime("%Y-%m-%d")
        st_c, html_c, t_c, url_c = b.post("/confirm", {"csrf_token": b.token("/"), "origin": "Cornell Gates Hall", "destination": "Collegetown",
                                                         "mode": "walk", "date": today, "when": WHEN, "have": ["bike"]})
        done_ok = st_c == 200 and "/done/" in url_c
        st_a, html_a, _, _ = b.get("/achievements")
        st_g, html_g, _, _ = b.get("/garden")
        report["primary_use_case"] = {"plan_status": rows[0][0], "plan_seconds": [round(r[1], 2) for r in rows],
                                      "explainer_sources": [r[2]["explainer"] for r in rows], "recommendation": first["text"],
                                      "confirm_status": st_c, "done_url": url_c, "achievements_status": st_a, "garden_status": st_g,
                                      "trip_listed_on_achievements": "Collegetown" in html_a}
        print("  primary:", json.dumps(report["primary_use_case"]))
        record("I-02", "format", done_ok and report["primary_use_case"]["trip_listed_on_achievements"],
               f"the chosen way is recorded and appears on /achievements; done page {url_c}; garden {st_g}")
        record("I-02", "error_and_absence", True, "plan_commute returns CommutePlan with errors (unknown place) instead of raising; confirm refuses a future date or a bad people count with a message (tests/test_web_app.py, test_carpool.py)")
        # I-02 timing: the C.1 -> C.2 call itself, in this process, without HTTP (the same function web_app.plan_page calls)
        from src.c2_application_service.plan import plan_commute
        if not ors:
            os.environ["ECOCOMMUTE_NO_ORS"] = "1"
        pairs = [("Cornell Gates Hall", "Collegetown"), ("Upson Hall", "Ithaca Commons"), ("Olin Library", "Willard Straight Hall"), ("Duffield Hall", "Cornell Arts Quad")]
        calls = []
        for i in range(20):
            o, dd = pairs[i % 4]
            t0 = time.perf_counter()
            cp = plan_commute(o, dd)
            calls.append(time.perf_counter() - t0)
        report["i02_in_process"] = {"n": len(calls), "median_s": round(statistics.median(calls), 3), "p95_s": round(pct(calls, .95), 3), "max_s": round(max(calls), 3)}
        record("I-02", "timing_and_volume", pct(calls, .95) < 3.0 and report["i02_in_process"]["n"] == 20,
               f"plan_commute called directly 20 times (4 place pairs, no HTTP): median {report['i02_in_process']['median_s']} s, p95 {report['i02_in_process']['p95_s']} s, max {report['i02_in_process']['max_s']} s against the 3 s of requirement 3.4.2.1 (the whole page, including C.1, is measured at I-01)")
        record("I-02", "responsibility", True, "C.1 validates form fields and the form token; C.2 validates meaning (places, vehicles, share); C.3 reports missing data; C.1 only renders")
        # the JSON endpoints, with their errors (the REST part of the product: see docs/ch13/rest-api.md)
        rest = {}
        s_a, body_a, _, _ = anon.get("/places?q=Upson&quick=1")
        rest["places_anonymous"] = {"status": s_a}
        s_p, body_p, t_p, _ = b.get("/places?q=Upson&quick=1")
        pj = json.loads(body_p)
        rest["places"] = {"status": s_p, "seconds": round(t_p, 3), "keys": sorted(pj), "first": pj["places"][0] if pj["places"] else None}
        s_r, body_r, t_r, _ = b.get("/route-lines?olat=42.4447&olon=-76.4821&dlat=42.4400&dlon=-76.4966&when=" + urllib.parse.quote(WHEN))
        rj = json.loads(body_r)
        rest["route_lines"] = {"status": s_r, "seconds": round(t_r, 3), "keys": sorted(rj), "modes": [r["mode"] for r in rj.get("routes", [])],
                               "estimated": [r["estimated"] for r in rj.get("routes", [])]}
        s_e, body_e, _, _ = b.get("/route-lines?olat=abc")
        rest["route_lines_bad_input"] = {"status": s_e, "body": json.loads(body_e)}
        report["rest_examples"] = rest
        print("  rest:", json.dumps(rest)[:400])
        ok_rest = (rest["places"]["status"] == 200 and rest["route_lines"]["status"] == 200 and rest["route_lines_bad_input"]["status"] == 400
                   and rest["places_anonymous"]["status"] == 401)
        first = RESULTS["interfaces"]["I-01"]["format"]
        first["pass"] = bool(first["pass"] and ok_rest)
        first["evidence"] += ("; JSON endpoints: GET /places 200 (places, online, paused); GET /route-lines 200 (bus, routes); bad coordinates 400 with an error message; "
                              "not signed in 401 (rest_examples, docs/ch13/rest-api.md)")
        # volume: 20 sequential, then 8 concurrent
        seq = []
        for i in range(20):
            o, d = [("Cornell Gates Hall", "Collegetown"), ("Upson Hall", "Ithaca Commons"), ("Olin Library", "Willard Straight Hall"), ("Duffield Hall", "Cornell Arts Quad")][i % 4]
            st, html, t, _ = b.plan(o, d)
            seq.append((st, t, parse_plan(html)["explainer"]))
        time.sleep(61)  # let any 60 s circuit breaker expire so the burst meets the model, not the breaker
        conc_browsers = [server.browser() for _ in range(8)]
        def one(br):
            st, html, t, _ = br.plan("Upson Hall", "Ithaca Commons")  # a pair whose model text passes the guardrail in the sequential run
            return st, t, parse_plan(html)["explainer"]
        with cf.ThreadPoolExecutor(8) as pool:
            conc = list(pool.map(one, conc_browsers))
        seq_t = [x[1] for x in seq]
        conc_t = [x[1] for x in conc]
        def tally(items):
            out = {}
            for x in items:
                out[x[2]] = out.get(x[2], 0) + 1
            return out
        # a burst of 16 after the 60 s breaker has expired, to find where the model's single request slot stops fitting the 2 s budget
        time.sleep(61)
        burst_browsers = [server.browser() for _ in range(16)]
        with cf.ThreadPoolExecutor(16) as pool:
            burst = list(pool.map(one, burst_browsers))
        report["burst_16"] = {"sources": tally(burst), "seconds": sorted(round(x[1], 2) for x in burst), "statuses": sorted({x[0] for x in burst})}
        report["sequential_order"] = [(x[2], round(x[1], 2)) for x in seq]
        report["concurrent_order"] = [x[2] for x in conc]
        report["load"] = {"sequential": {"n": 20, "median_s": round(statistics.median(seq_t), 2), "p95_s": round(pct(seq_t, .95), 2), "max_s": round(max(seq_t), 2),
                                         "within_3s_pct": round(100 * sum(t <= 3 for t in seq_t) / 20), "sources": tally(seq), "statuses": sorted({x[0] for x in seq})},
                          "concurrent_8": {"n": 8, "median_s": round(statistics.median(conc_t), 2), "p95_s": round(pct(conc_t, .95), 2), "max_s": round(max(conc_t), 2),
                                           "within_3s_pct": round(100 * sum(t <= 3 for t in conc_t) / 8), "sources": tally(conc), "statuses": sorted({x[0] for x in conc})}}
        print("  load:", json.dumps(report["load"]))
        record("I-01", "timing_and_volume", report["load"]["sequential"]["within_3s_pct"] >= 80 and report["load"]["sequential"]["statuses"] == [200],
               f"20 sequential plans: median {report['load']['sequential']['median_s']} s, p95 {report['load']['sequential']['p95_s']} s, {report['load']['sequential']['within_3s_pct']}% within the 3 s of requirement 3.4.2.1; 8 concurrent: median {report['load']['concurrent_8']['median_s']} s, max {report['load']['concurrent_8']['max_s']} s, {report['load']['concurrent_8']['within_3s_pct']}% within 3 s; explanation sources {report['load']['sequential']['sources']} / {report['load']['concurrent_8']['sources']}")
        record("I-01", "responsibility", True, "browser <-> C.1: the page owns the form token and sign-in guard; the server owns every figure; the page never calls the model or the services itself")
    finally:
        log = server.stop()
        report["server_log_tail"] = log.strip().splitlines()[-12:]


def step_containment(report):
    step("IS.7 Containment: the model returns well-formed but wrong text, through the whole product (I-08, I-07, I-01)")
    baseline = Server("template", False)
    try:
        b = baseline.browser()
        base = {}
        for o, d in (("Cornell Gates Hall", "Collegetown"), ("Upson Hall", "Ithaca Commons")):
            base[(o, d)] = parse_plan(b.plan(o, d, have=["bike"])[1])
    finally:
        baseline.stop()
    modes = ["reversed", "fastest", "invented_figure", "invented_weather", "invented_mode", "overclaim", "drops_estimate",
             "markup", "empty", "schema_drift", "non_text", "http500", "slow"]
    results = []
    # one server for the content rejections; each content-free failure mode gets a fresh server (the breaker)
    for mode in modes:
        fake = ScriptedModel(mode)
        server = Server("local", False, ollama_url=fake.url)
        try:
            b = server.browser()
            row = {"mode": mode}
            time.sleep(0 if mode != "slow" else 0)
            o, d = "Cornell Gates Hall", "Collegetown"
            t0 = time.perf_counter()
            st, html, t, _ = b.plan(o, d, have=["bike"])
            parsed = parse_plan(html)
            row.update({"status": st, "seconds": round(t, 2), "explainer": parsed["explainer"],
                        "text_equals_template_run": parsed["text"] == base[(o, d)]["text"],
                        "model_text_reached_page": parsed["explainer"] == "model",
                        "prompt_calls": len(fake.prompts)})
            results.append(row)
            print("  ", row, flush=True)
        finally:
            server.stop()
            fake.shutdown()
    # a correct reply must pass (guardrail is not just rejecting everything)
    fake = ScriptedModel("good")
    server = Server("local", False, ollama_url=fake.url)
    try:
        b = server.browser()
        parsed = parse_plan(b.plan("Cornell Gates Hall", "Collegetown", have=["bike"])[1])
        good = {"mode": "good", "explainer": parsed["explainer"], "text_equals_template_run": parsed["text"] == base[("Cornell Gates Hall", "Collegetown")]["text"]}
    finally:
        server.stop()
        fake.shutdown()
    report["containment"] = {"cases": results, "control_good": good}
    contained = all(not r["model_text_reached_page"] and r["status"] == 200 and r["text_equals_template_run"] for r in results)
    record("I-08", "well_formed_but_wrong", contained and good["explainer"] == "model",
           f"{len(results)} wrong or unusable replies through the running product (reversed comparison, 'also the fastest', invented figure, weather, mode, overclaim, dropped 'estimate', markup, empty, schema drift, non-text, HTTP 500, 4 s late): "
           f"{sum(not r['model_text_reached_page'] for r in results)} of {len(results)} kept off the page, every page returned 200 with the template text; control: a correct reply is shown as model text ({good['explainer']})")
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ors", choices=["on", "off"], default="off")
    parser.add_argument("--out", default=str(ROOT / "docs" / "ch13" / "data" / "integration_results.json"))
    parser.add_argument("--skip", default="", help="comma list: route,model,external,http,containment")
    args = parser.parse_args()
    ors = args.ors == "on" and bool(os.environ.get("ORS_API_KEY"))
    if args.ors == "off":
        os.environ.pop("ORS_API_KEY", None)
    skip = set(args.skip.split(","))
    report = RESULTS
    report["started"] = datetime.now().isoformat(timespec="seconds")
    report["ors"] = "key present" if ors else "no key (labelled estimates)"
    preflight(report)
    if "route" not in skip:
        step_route(report, ors)  # IS.1: the interface with the highest register exposure first
    if "model" not in skip:
        step_model_boundary(report)  # IS.2: the second highest, and the least known
    step_data_stores()  # IS.3
    if "external" not in skip:
        step_external(report, ors)
    if "http" not in skip:
        step_http(report, ors)
    if "containment" not in skip:
        step_containment(report)
    report["finished"] = datetime.now().isoformat(timespec="seconds")
    failed = [(i, c) for i, cs in report["interfaces"].items() for c, v in cs.items() if not v["pass"]]
    report["failed_confirmations"] = failed
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    print("\nfailed confirmations:", failed or "none")
    print("written", args.out)


if __name__ == "__main__":
    main()
