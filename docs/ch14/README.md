# Chapter 14: Verification, Validation, and Transition

| File | What it is |
|---|---|
| `EcoCommute_Team6_Ch14_Verification_Validation_and_Transition.docx` | The report (generated; do not edit by hand) |
| `build/criteria14.py` | The pre-registered plan: the two needs, the eight verification requirements, methods, success criteria, thresholds, seeds and the Test Cases. Its SHA-256 is in `data/criteria_freeze.json` |
| `verify/run_verification.py` | The harness: runs TC.1 to TC.11 (and the diagnostics TC.5b, TC.7b) and writes `data/verification_results.json`. Every threshold is read from `criteria14.py` |
| `verify/model_quality.py` | File-level quality check of an Innoslate export (unnamed, duplicates, broken traces, orphans, verification links) |
| `data/` | Results of the runs, the first run before the correction (`..._run1_before_correction.json`), the criteria freeze, the quality report, the clean-machine record, sample pages |
| `build/data14.py`, `build/content14.py` | Verdicts, VCRM rows, decision records and the text tables of the report |
| `build/build_report.py`, `build/figures14.py`, `build/make_adr.py` | Rebuild the report, its figures and ADR 0016 |
| `handover/HANDOVER.md` | The handover package as a standalone file |
| `innoslate/` | Screenshots of model 11.7 imported into Innoslate (the team adds them; see its README) |

The model is `docs/model/EcoCommute_11.7_C14_verification.xml`, built by `docs/model/scripts/build_model_11_7.py` from 11.6 and the results.

Rebuild after changing a result or a table (the order matters: the report reads the model):

```powershell
python docs/ch14/verify/model_quality.py docs/model/EcoCommute_11.7_C14_verification.xml --out docs/ch14/data/model_quality.json
python docs/model/scripts/build_model_11_7.py
python docs/ch14/verify/model_quality.py docs/model/EcoCommute_11.7_C14_verification.xml --out docs/ch14/data/model_quality.json
python docs/ch14/build/figures14.py
python docs/ch14/build/make_adr.py
python docs/ch14/build/build_report.py
```

Repeat the measurement (needs the pinned requirements plus numpy and scipy, Ollama with `qwen2.5:1.5b`, a built bus index and a routing key; about 25 minutes):

```powershell
python docs/ch14/verify/run_verification.py
python docs/ch14/verify/run_verification.py --only tc5b,tc7b
```
