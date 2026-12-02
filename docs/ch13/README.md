# Chapter 13: Implementation and Integration

| File | What it is |
|---|---|
| `EcoCommute_Team6_Ch13_Implementation_and_Integration.docx` / `.pdf` | The report (generated; do not edit by hand) |
| `integration/run_integration.py` | The real-stack harness: runs the interfaces I-01 to I-09 against Ollama, live Open-Meteo, live routing, the TCAT index and the Flask app, and writes a JSON record |
| `data/integration_results.json` | Measured results, routing key present (the report reads its numbers from here) |
| `data/integration_results_no_ors.json` | The HTTP steps again with `ECOCOMMUTE_NO_ORS=1` (labelled estimates) |
| `rest-api.md` | The HTTP interface of the product: the two JSON endpoints and the page routes, with requests, responses and errors |
| `build/data13.py` | Single source of the traceability, interfaces, defects, divergence records, acquisitions, sequence |
| `build/build_report.py`, `build/figures.py`, `build/make_adr.py`, `build/modelquery.py` | Rebuild the report, its figures and ADR 0014 |
| `figures/` | Drawn figures used in the report |
| `innoslate/` | Screenshots of model 11.6 imported into Innoslate (the team adds them; see its README) |

Rebuild after changing a table or a result:

```powershell
python docs/ch13/build/figures.py
python docs/ch13/build/make_adr.py
python docs/model/scripts/build_model_11_6.py
python docs/ch13/build/build_report.py
```

Repeat the measurement (needs Ollama with `qwen2.5:1.5b`, a built bus index and, for `--ors on`, a routing key; about 3 minutes, two 61 s pauses to let the circuit breaker close):

```powershell
python docs/ch13/integration/run_integration.py --ors on --out docs/ch13/data/integration_results.json
python docs/ch13/integration/run_integration.py --ors off --skip route,model,external,containment --out docs/ch13/data/integration_results_no_ors.json
```

## Demonstration script

See Section 9.2 of the report. In short: start the server with `ECOCOMMUTE_EXPLAINER=local`, wait for `Explanation model warm-up: ready`, sign in, plan Upson Hall to Ithaca Commons, read the recommendation and who wrote the sentence, confirm the trip, open Achievements and the garden, stop Ollama and plan again to show the template fallback.
