# HTTP and REST interface of the product

`contracts/api-v1.yaml` describes the four internal operations of F.2.2 (reference data). This file describes the interface the browser uses: the routes of `src/c1_web_front_end/web_app.py` and `auth.py`. Two are JSON endpoints (a REST-style read API); the rest return pages or redirects. Every route except `/login` and `/register` needs a signed-in session; a form post needs the form token (`csrf_token`) of the session. Measured examples of each JSON call, including its errors, are written by `docs/ch13/integration/run_integration.py` to `rest_examples` in `docs/ch13/data/integration_results.json`.

## JSON endpoints

### GET /places

Place suggestions for the text typed so far (use case UC.3.14).

| | |
|---|---|
| Query | `q` text (required to get matches); `quick=1` answers at once from sample places and what is cached, without calling the online service |
| 200 | `{"places": [{"label": str, "lat": float, "lon": float}], "online": bool, "paused": bool}`; `online` says whether the live geocoder is in use, `paused` that it is in its cool-down after a refusal |
| 401 | `{"error": "Log in first."}` when not signed in |
| Call chain | web_app.places_api -> c3 route_adapter.suggest_places -> persistent cache, then HeiGIT Pelias (I-05) |

### GET /route-lines

Drive, walk and bike lines between two points, and the bus if there is one, for the map (UC.3.3, UC.3.6).

| | |
|---|---|
| Query | `olat`, `olon`, `dlat`, `dlon` (finite numbers in range, required); `when` (local date-time, optional, default now) |
| 200 | `{"bus": null or an object with route, times, stops and line, "routes": [{"mode", "distance_km", "duration_min", "estimated": bool, "path": [[lat, lon], ...]}]}`; `estimated` is true when the figure is a labelled straight-line estimate, not a routed one |
| 400 | `{"error": "Give olat, olon, dlat and dlon as coordinates."}` for missing or out-of-range numbers; `{"error": ...}` for a bad `when` or a place pair the router cannot use |
| 401 | `{"error": "Log in first."}` when not signed in |
| Call chain | web_app.route_lines_api -> c3 route_adapter.preview_routes (HeiGIT directions, I-05; labelled estimate when the key, host or quota fails) and c2 bus_planner (I-06) |

## Page routes

| Method and path | Purpose | Success | Errors |
|---|---|---|---|
| GET, POST `/` and `/compare` | Plan a trip: compare every way and recommend one | 200 page | 200 page with a message for empty or unknown places; 400 or 403 for a missing form token |
| POST `/confirm` | Record the way the Commuter took | 302 to `/done/N` | 200 page with errors (bad date, people count); 302 to `/consent` when consent is required and not recorded |
| GET `/done/N` | Result and badges of the N-th trip | 200 | 302 to `/` when N does not exist |
| GET `/achievements`, `/garden` | Progress pages | 200 | 302 to `/login` when not signed in |
| GET, POST `/consent` | Record consent before the first trip | 200 form, 302 on consent | 400 when the box is not ticked |
| GET, POST `/login`, `/register` | Sign in; create an account with an invite code and consent | 302 | 401 wrong name or password; 400 bad invite or no consent |
| GET, POST `/account`, GET `/account/export`, POST `/logout` | Account settings, own-data export, sign out | 200, JSON file, 302 | 400 on a wrong current password or confirmation word |
| POST `/demo`, `/reset` | Load labelled sample trips; clear the account's trips | 302 | |

## What is and is not specified

The two JSON endpoints and the routes above are exercised by the harness (interface I-01) and by `tests/test_web_app.py`, `tests/test_auth_web.py` and `tests/test_consent.py`. There is no machine-readable (OpenAPI) description of these routes; this file is the specification. Whether the course's REST API wording is met by these routes, or needs an OpenAPI file for them, is for the team to confirm.
