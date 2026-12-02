# ADR 0013: Fixes made by the Chapter 13 integration run

Status: **Accepted** (decision date: 2026-12-01). Not yet merged into main; the work is in the working tree of branch `docs/ch11-merge-status`.

## Context

Chapter 13 ran the whole product against the real services for the first time: the local model (Ollama 0.40.19, qwen2.5:1.5b), live Open-Meteo, live HeiGIT OpenRouteService, the TCAT index, an account database and the Flask application under waitress, with the harness `docs/ch13/integration/run_integration.py`. Mocked tests had passed throughout. The run found eight defects (report Section 7, `docs/ch13/build/data13.py`, DEFECTS). Six were fixed in code or in the build; two are recorded as open. This ADR records the six decisions.

## Decisions

1. **Warm the model at start-up (D-1).** The first call after the model server starts is slower than the 2 s reply budget while the model loads (measured 1.8 s with the file cached, 58 s after an interrupted load; ADR 0011 had 44.7 s), so the circuit breaker opened and the model stayed unused. `explainer.warm_model(timeout_s=120)` makes one tiny call with a longer timeout, returns `off`, `ready` or `unavailable: <why>`, and `main_web` runs it on a daemon thread and prints the result. The 2 s budget of a plan is unchanged. Rejected: raising the 2 s budget (it would spend the 3 s page budget of requirement 3.4.2.1 on every call).
2. **Record who wrote the explanation (D-2).** `Recommendation.reason_source` is `template`, `model` or `template-fallback`; the plan page carries it as `data-explainer` and says when the wording is the model's and was checked. It defaults to `template`, so no caller breaks.
3. **Move the routing hosts (D-3).** The provider retired `api.openrouteservice.org` on 2026-11-24 (HTTP 410). The defaults are now `https://api.heigit.org/openrouteservice` and `https://api.heigit.org/pelias/v1`; `ORS_BASE_URL` and `ORS_GEOCODE_URL` override them; the name cache resolves `api.heigit.org`. The geocoder path in the one test that hard-coded it was made path-agnostic. The labelled-estimate fallback worked as designed while the old host was dead.
4. **Pin every dependency (D-4).** `requirements.txt` now has exact versions (Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, itsdangerous 2.2.0, click 8.5.1, blinker 1.9.0, MarkupSafe 3.0.4, waitress 3.0.2, tzdata 2026.6 on Windows), taken from a fresh environment that passed the suite.
5. **A way to run without the routing key (D-6).** `ECOCOMMUTE_NO_ORS=1` makes `load_ors_key` return no key without reading `.env` or the Windows environment, so the labelled-estimate path can be shown on a machine that has a key.
6. **Documentation brought in line with the code (D-5).** README, `docs/environment.md` and `docs/ch13/README.md` describe what was run.

## Consequences

- Ten new tests in `tests/test_integration_ch13.py` (warm-up, provenance, page, host move) and one in `tests/test_key_loader.py`; 494 tests pass on a clean copy with the pinned requirements and the bus index built.
- Open and not decided here: D-7 (five bus-index tests skip on CI because the feed cannot be committed) and D-8 (sixteen simultaneous plans exceed 3 s because the server has 8 threads and the local model answers one request at a time; no requirement states a concurrency level).
- The routing provider's terms page could not be read on 2026-12-01; the free-plan limits in `docs/risks.md` are from earlier documentation.
