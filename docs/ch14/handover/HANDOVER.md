# EcoCommute handover package (Chapter 14)

For a reader who has never seen the project and has a clean Windows 11 computer. The same content, with the evidence behind it, is Section 8 of the Chapter 14 report. Everything below is written from the files of this repository; the commands are the ones used in the clean-machine check of 2026-12-02 (Section 8.7 of the report).

## 1. What you are receiving

EcoCommute is a web application that compares the ways to get between two places (drive, walk, bike, scooter, the Ithaca TCAT bus), estimates the CO2e of each, recommends one with a sentence of explanation, and keeps a record of the trips a person confirms. It is a pilot-stage product for a small invited group, not a public service. It runs on one computer.

| Item | Where |
|---|---|
| Source code and tests | <https://github.com/sysen5151-fall2026/TEAM-6.git>, branch `main` |
| Requirements | `SPEC.md` and the Innoslate model `docs/model/EcoCommute_11.7_C14_verification.xml` |
| This package | `docs/ch14/handover/HANDOVER.md` |
| Results of verification | `docs/ch14/data/verification_results.json` |

## 2. What you need

| Need | Detail | Required |
|---|---|---|
| Computer | Windows 11 (tested); Python 3.12 (tested on 3.12.10); about 1.3 GB of disk with the model, about 250 MB without | yes |
| Git | any recent version | yes |
| Internet | to install packages, to build the bus index, and every time a plan is made (weather, routes) | yes |
| OpenRouteService key | free, from <https://openrouteservice.org>; without it every distance is a labelled straight-line estimate | recommended |
| Ollama and `qwen2.5:1.5b` | free; about 1 GB download; without it the explanation sentence is the template's | optional |

## 3. Install (about 15 minutes)

Run in PowerShell. Each command is one step; stop at the first one that fails and read Section 7.

```powershell
git clone https://github.com/sysen5151-fall2026/TEAM-6.git
cd TEAM-6
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m src.update_transit
.venv\Scripts\python -m unittest discover -s tests -t .
```

Expected: the last command ends with `OK` and no failures (519 tests at the time of writing, none skipped when the bus index is built; with the index missing five transit tests skip).

Optional, the routing key (free; get it first):

```powershell
$env:ORS_API_KEY = "your-key"
```

or put one line `ORS_API_KEY=your-key` in a file named `.env` in the project folder (git ignores it). The server prints which of the two it used.

Optional, the local language model:

```powershell
ollama pull qwen2.5:1.5b
$env:ECOCOMMUTE_EXPLAINER = "local"
```

## 4. Create accounts and start

The site is invite-only. Make one invite code and give it to each person:

```powershell
.venv\Scripts\python -m src.manage create-invite --label "first group"
```

The code is printed once. Then start the server:

```powershell
.venv\Scripts\python -m src.main_web
```

Open <http://127.0.0.1:5000>, choose **Create an account**, fill in a user name, a password (at least 6 characters, twice) and the invite code, and agree to take part (the consent box is required).

The start-up lines tell you what is switched on: the routing key found or not, the bus schedule found or not (with its end date), the number of accounts, and, if the model is on, `Explanation model warm-up: ready` after up to a minute.

## 5. Operate

| Task | How |
|---|---|
| Plan a trip | Plan page: pick a start and a destination (suggestions appear while you type), tick a bike or scooter if you have one, choose the leaving time, press Compare. Read the cards and **Why this recommendation?** |
| Record a trip | **Choose this way** on the way you took. The done page shows the saving; **Achievements** and **Garden** show progress |
| List accounts, invites | `.venv\Scripts\python -m src.manage users` and `... invites` |
| Reset a password | `.venv\Scripts\python -m src.manage set-password NAME` |
| Delete an account and its trips | `.venv\Scripts\python -m src.manage delete-user NAME` (a person can also do it on **My account**) |
| Back up | `.venv\Scripts\python -m src.manage backup` writes a consistent copy to `data\backups\` |
| Stop the server | Ctrl+C in its window. When the computer is off the service is off |
| Measure availability | `.venv\Scripts\python -m src.service_check http://127.0.0.1:5000 --minutes 60` |

## 6. Data the product depends on

| Data | Source | Refresh | What breaks when it changes or is missing |
|---|---|---|---|
| Emission factors | Compiled into `src/c0_2_reference_data/published_factors.py`: EPA GHG Emission Factors Hub, January 2025, tailpipe only. Walk and bike are 0 by assumption. Scooter and carpool are labelled placeholders | When EPA publishes a new table: edit the file, re-review (`docs/factor-review.md`), run the tests | A wrong factor changes every figure; the version identifier on the page (`epa-hub-2025-01`) must change with it |
| Bus schedule | TCAT GTFS feed, downloaded by `python -m src.update_transit` into `data/tcat/tcat.sqlite` (not in git: terms of redistribution unknown) | Current feed ends **2026-12-19**; run the command whenever TCAT publishes a new one | After the end date the bus card says there is no bus service and why. Nothing else breaks |
| Routes and places | OpenRouteService public API (free plan: 40 requests a minute, 2,000 a day). Answers are kept in `data/app.sqlite` | Automatic | On refusal, a missing key or a host change the product shows straight-line estimates, labelled as such, for that way; a 60-second pause follows a refusal |
| Weather | Open-Meteo public API, no key, current condition at the start place (not the forecast for the trip hour) | Automatic | If it does not answer in 1 s the recommendation says the weather rules were not applied |
| Explanation text | Ollama `qwen2.5:1.5b` on this computer, optional | Pinned by name and digest (`65ec06548149`) | Absent, slow or wrong: the template sentence is shown (see Section 7) |
| Accounts and trips | `data/app.sqlite`, one file on the host computer | Back up | Loss of the file loses every account and trip |

## 7. Known limits, and what the system does

| Limit | What the system does | What you do |
|---|---|---|
| More than about 8 people planning at the same moment (16 gave 14 of 80 plans slower than 3 s in the Chapter 14 test) | The page still arrives, 3.5 to 3.8 s at worst, with correct figures | Keep the pilot under 8 simultaneous planners, or run with the model off (`ECOCOMMUTE_EXPLAINER` unset) |
| The routing service refuses, is down or the key is missing | Straight-line x detour estimate for that way, labelled "estimate (straight line x detour factor)" | Check the key and the free quota; the estimate is not a routed distance |
| Weather is the current condition at the start place | Says so on the page | Do not read it as the forecast for the trip hour |
| Scooter and carpool factors | Labelled placeholders | Do not quote them as measured |
| Bus times are the published timetable | Says so on the page; no live positions, no transfers | A late bus is not shown |
| Group-size threshold of 5, the consent wording, the 3 s target await the sponsor's confirmation | Built as written | Confirm or change them before the pilot |
| Accessibility checked by an automated subset only | none | Run a keyboard and screen-reader walk-through before the pilot |

### When not to trust the language model's sentence

The model only rephrases a sentence the product has already calculated. It is switched off by default and its text is shown only if a guardrail finds every figure, mode and comparison in it in the calculated result. Even so:

1. **Unchecked text is never shown.** Without the model, or when the model is late (more than 2 s), absent, unloaded, returns the wrong shape, or its text fails the check, the page shows the template sentence and the page's note under **Why this recommendation?** says who wrote it (`data-explainer` is `template`, `template-fallback` or `model`). If the note "Wording by the local language model" is absent, the template wrote it.
2. **The first call after a cold start** can be slower than the budget: the server loads the model at start-up and prints `warm-up: ready`; until then the template is used.
3. **In a recorded test, the raw model answered wrongly in 21 of 40 cases** (Chapter 11, reversed comparisons, an invented "also the fastest"). Never remove the guardrail, never read the model's raw reply, and re-run the guardrail tests (`tests/test_c4_guardrail.py`, `tests/test_integration_ch13.py`) whenever the model name, its digest or Ollama's version changes.
4. **What the guardrail cannot see:** tone, advice or causes not made of numbers, modes and comparisons ("this will help the planet" is rejected as an overclaim, but a new kind of claim is not known). The explanation is decision support, not a guarantee of savings.
5. **Where the figures come from** is stated by the page (factor source and version, distance convention, route source). A figure labelled "estimate" is an estimate.

## 8. Support, retirement

See Sections 9 and 10 of the report: who maintains it, what to do routinely, the first three likely failures, and how to retire the service and dispose of the data (export the approved aggregates, delete accounts, delete `data\app.sqlite` and its backups, delete the model files and caches).
