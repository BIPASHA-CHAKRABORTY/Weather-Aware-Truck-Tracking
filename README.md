# WeatherRoute: weather-aware truck routing

A React + Django app that compares up to three driving routes by the weather a truck will meet **when it gets to each point**, adjusted for load weight, and recommends the safest one.

## Features
- Origin and destination autocomplete, departure time, load weight, 10 / 25 / 50 mile checkpoints.
- Up to three routes from a routing API, each with distance, travel time, ETA, risk miles, average risk and safety status.
- Checkpoints on the real road geometry, each with the forecast for its estimated arrival time.
- Wind, rain, snow and load-weight rules from the assignment, with an explanation for every load warning.
- Map with all routes, checkpoint markers and popups, a corridor heatmap (risk, wind, rain or snow) and a 0–48 hour slider.
- Recommendation with reasons, comparison cards, risk-miles chart and checkpoint table.
- Missing forecasts are shown as unavailable, never as low risk. Provider failures are shown as errors.

## Stack
React 19, Vite, Tailwind CSS 4, React Router, Axios, MapLibre GL JS, Recharts · Django 6, Django REST Framework · SQLite locally, PostgreSQL through `DATABASE_URL`.

## Architecture
```
React ──/api──> DRF views ──> analysis_service
                               ├─ geocoding_service      TomTom Search | Photon
                               ├─ routing_service        TomTom (truck) | OSRM (car)
                               ├─ checkpoint_service     positions, segments, ETAs
                               ├─ weather_service        WeatherAPI (if configured) or Open-Meteo, cached
                               ├─ risk_engine            all thresholds and load rules
                               ├─ heatmap_service        per-segment risk for +0..48 h
                               └─ recommendation_engine  risk miles and ranking
```
Business rules live only in the backend services. The slider needs no further weather calls: one hourly series per location covers both the arrival times and the 48 hour window.

## Folders
```
backend/   config/  routing/{models,serializers,views,urls,services/,tests/}
frontend/  src/{components,pages,layouts,services,hooks,utils,styles}
docs/      WALKTHROUGH.md (Loom outline and live checklist)
render.yaml
```

## External providers
| Need | Provider | Key | Limits to know |
|---|---|---|---|
| Truck routing (recommended) | TomTom Routing | free key | daily free quota; see developer.tomtom.com/pricing |
| Routing without a key | OSRM public demo | none | **car profile**, about 1 request/s, no uptime guarantee |
| Autocomplete | TomTom Search, or Photon without a key | | Photon is a fair-use public service |
| Weather | WeatherAPI (if configured), otherwise Open-Meteo | `WEATHERAPI_API_KEY` (optional) | WeatherAPI free tier provides hourly forecasts for 3 days; otherwise Open-Meteo limits apply |
| Basemap | OpenFreeMap + MapLibre | none | public service |

openrouteservice was not chosen: its public API offers alternative routes only for trips up to 100 km. Weather data by [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).

## Configuration
Copy `backend/.env.example` to `backend/.env`. Keys stay on the server; the browser never receives one. Set `TOMTOM_API_KEY` for truck routing. Set `WEATHERAPI_API_KEY` to use WeatherAPI; without it, the backend uses Open-Meteo. `frontend/.env.example` only holds the backend URL and map style.

## Run locally
Needs Python 3.12+ and Node 20.19+ (or 22.12+).

Backend (Windows PowerShell: use `.venv\Scripts\Activate.ps1` and `copy`):
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver        # http://127.0.0.1:8000/api/status/
```
Frontend, in a second terminal:
```bash
cd frontend
npm install
npm run dev                       # http://localhost:5173
```

## Database
SQLite (`backend/db.sqlite3`) by default. For PostgreSQL set `DATABASE_URL=postgres://user:pass@host:5432/db`, then run `migrate`. The PostgreSQL path has not been exercised by the tests. Saved analyses are not pruned automatically.

## API
| Method | Path | Purpose |
|---|---|---|
| POST | `/api/routes/analyze/` | run an analysis |
| GET | `/api/routes/{id}/` | route summary and geometry |
| GET | `/api/routes/{id}/checkpoints/` | checkpoints with weather and risk |
| GET | `/api/routes/{id}/forecast/` | corridor segments for +0..48 h |
| GET | `/api/geocode/?q=` | autocomplete |
| GET | `/api/status/` | configured providers, last call result |

```json
{"origin": {"label": "Chicago, IL"}, "destination": {"label": "Denver, CO"},
 "departure": "2030-01-15T08:00:00-06:00", "load_lb": 42000, "interval_mi": 25}
```
(use a departure in the next 30 days). Errors look like `{"error": {"code", "message", "fields"}}`.

## How the numbers are calculated
- **Boundaries.** The assignment's ranges share endpoints, so a shared endpoint takes the higher level (rain 0.25 is High). "No Travel" for rain and snow is strictly above 1.00 and 3.0 in/hr. Load limits are strictly "over" 30,000 and 40,000 lb. Decimal wind such as 34.9 mph stays in the lower band until 35.
- **Segments.** A checkpoint covers the road halfway to each neighbour; the first starts at mile 0, the last ends at the destination. The final partial interval always gets a destination checkpoint (a remainder under 0.5 mi is merged).
- **ETA.** Provider travel time along the geometry, linearly interpolated. No rest breaks.
- **Weather timing.** Wind at the nearest hour; rain (including showers) and snow from the hourly total containing the arrival. Sustained wind is classified, gusts are informational.
- **Average risk.** Distance-weighted, Low = 0 … No Travel = 4, over miles with a forecast.
- **Ranking.** Fewest Severe miles, fewest High miles, lowest average risk, shortest time. Ties are judged at 0.1 mi, 0.001 risk and 1 minute.

### Two interpretations beyond the assignment text
1. The priority list does not mention No Travel. A route with any No Travel miles is never recommended; if all have them, the app says not to depart.
2. A route with missing forecast miles ranks behind fully forecast routes.

### Three routes
When the provider returns fewer than three alternatives, the app asks it for routes through a point beside the main route. A result is kept only if it overlaps existing routes by 80% or less, has no out-and-back spur and takes at most 1.5× as long. It is labelled "via detour point". If three still cannot be found, the app says so.

## Tests
```bash
cd backend && DJANGO_DEBUG=true python manage.py test routing   # 39 tests
cd frontend && npm test && npm run build
```
Tests replace the HTTP layer with synthetic responses in the providers' documented shapes (`routing/tests/fakes.py`). **They do not prove live provider behaviour**; run the checklist in `docs/WALKTHROUGH.md` before submitting.

## Deployment
**Backend (Render).** Push to GitHub, then in Render choose New → Blueprint and select the repository (`render.yaml`). Set `CORS_ALLOWED_ORIGINS` to the frontend URL, and optionally `TOMTOM_API_KEY`, `WEATHERAPI_API_KEY`, and `DATABASE_URL`. When `WEATHERAPI_API_KEY` is configured, the backend uses WeatherAPI for weather; otherwise it uses Open-Meteo. `DJANGO_ALLOWED_HOSTS` picks up the Render hostname automatically.

**Frontend (Vercel).** Import the repository with root directory `frontend`, preset Vite (build `npm run build`, output `dist`). Set `VITE_API_BASE_URL=https://<your-api>.onrender.com`. `vercel.json` handles client-side routes.

Free tier notes: Render's free web service sleeps after 15 idle minutes (about a minute to wake) and has a temporary disk, so SQLite data is lost; its free Postgres expires after 30 days. Open the app a minute before a demo.

## Known limitations
- Without a TomTom key, routes and travel times are for cars.
- With a key, the weight sent to TomTom is load + `TRUCK_TARE_LB` (35,000 lb by default). Bridge height, hazmat and hours-of-service rules are not modelled.
- Forecasts reach up to 16 days with Open-Meteo or 3 days on the WeatherAPI free tier; farther arrivals show as unavailable.
- Very long trips at 10 mile spacing request several hundred locations and can approach Open-Meteo's per-minute limit.
- Weather is sampled on a grid of about 3.5 mi and cached for 15 minutes.
- Times are shown in the browser's time zone, not the local zone of each checkpoint.
- Trips over 3,500 miles are refused.
- A planning aid, not a safety guarantee.
