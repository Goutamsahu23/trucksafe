# TruckSafe

**Weather-aware route planning for truck drivers.**

Live: https://trucksafe-jet.vercel.app/

TruckSafe is a React and Django web application that compares truck-compatible routes using forecasted weather, cargo weight and estimated travel time. It samples weather along each route at the truck's estimated arrival time, evaluates risk using configurable thresholds and recommends the best eligible route according to a safety-first ranking policy.

The application also provides an interactive map, checkpoint-level weather details, route comparisons and a weather-risk corridor with a 0–48-hour forecast timeline.

> TruckSafe is a forecast-based decision-support prototype, not a navigation system or a guarantee of safe travel. Drivers must follow official weather advisories, road closures, vehicle restrictions and applicable driving regulations.

## Features

- Origin and destination autocomplete using geocoding.
- Departure date, time and timezone selection, with UTC normalization for backend calculations.
- Cargo weight input in pounds and selectable 10, 25 or 50-mile checkpoint intervals.
- Up to three distinct truck-compatible route alternatives, subject to road network and routing provider availability.
- Checkpoints along road geometry, including the origin and destination, with route-specific estimated arrival times.
- ETA-based weather forecasts, including sustained wind, gusts, rain, snow and temperature.
- Weather risk classification and load-based risk escalation using the assignment's thresholds.
- Distance-weighted route risk summaries and safety-first route recommendations.
- Interactive route map with risk-colored road segments and checkpoint weather popups.
- Route comparison cards showing distance, duration, departure, arrival, risk distribution, weather coverage and exclusion reasons.
- Weather-risk heatmap along the trip corridor, with a 0–48-hour forecast slider and missing-data indicators.
- Loading, empty and error states, API caching, throttling and responsive layout.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS v4 |
| Forms and validation | React Hook Form, Zod |
| API and server state | Axios, TanStack Query |
| Maps | Leaflet, React Leaflet, Leaflet.heat, OpenStreetMap |
| Date and time | Day.js |
| Backend | Python, Django, Django REST Framework |
| Database | PostgreSQL, psycopg |
| External API client | HTTPX |
| Geospatial processing | Shapely, PyProj |
| Routing and geocoding | OpenRouteService / HeiGIT |
| Weather forecasts | Open-Meteo |
| Testing | Pytest, pytest-django, Vitest, React Testing Library |

## Architecture

```mermaid
flowchart TD
    U[Truck driver] --> F[React dashboard]
    F -->|Location search| G[Geocoding API endpoint]
    G --> ORS[OpenRouteService / HeiGIT]
    F -->|Route analysis request| A[Django REST API]
    A --> R[Routing service]
    R --> ORS
    R --> C[Checkpoint and ETA service]
    C --> W[Weather service]
    W --> OM[Open-Meteo]
    W --> K[Risk calculation service]
    K --> S[Recommendation service]
    S -->|Routes, risks and recommendation| F
    F -->|Optional corridor request| H[Weather corridor service]
    H --> R
    H --> W
    H --> K
    H -->|Forecast frames| F
    A --> DB[(PostgreSQL)]
    A --- CA[Server-side cache]
    F --> M[Leaflet map / OSM tiles]
```

The backend owns the risk calculations and recommendation logic. The frontend collects inputs, submits requests and renders the backend results without independently re-ranking the routes.

PostgreSQL supports the Django application. The route-analysis pipeline does not require persistent storage of every journey; temporary API results use the configured server-side cache.

### Analysis workflow

1. Geocode the selected origin and destination.
2. Validate the departure timestamp, cargo weight and checkpoint interval.
3. Request truck-compatible route alternatives using the `driving-hgv` profile.
4. Attempt additional waypoint-based alternatives where necessary and filter duplicate or excessive-detour routes.
5. Generate checkpoints at the selected road-distance interval, including both endpoints.
6. Estimate arrival time at each checkpoint using route-step travel durations, with a distance-proportional fallback.
7. Retrieve and match hourly weather forecasts to each checkpoint ETA.
8. Evaluate wind, rain, snow and cargo-related risk, then calculate risk for each route segment.
9. Calculate route summaries, exclude unsuitable routes and rank eligible routes.
10. Render the recommendation, comparison cards, route geometry and weather details.
11. On demand, retrieve the corridor forecast and explore its 49 hourly frames without re-requesting forecasts on every slider movement.

## Weather risk model

The following thresholds are the continuous-value interpretation of the supplied assignment. At overlapping rain and snow boundaries, the higher risk category is used. The upper endpoints of 1.00 in/hr rain and 3.00 in/hr snow remain Severe because the No Travel rules explicitly use strict greater-than comparisons.

| Condition | Low (0) | Moderate (1) | High (2) | Severe (3) | No Travel (4) |
| --- | --- | --- | --- | --- | --- |
| Sustained wind (mph) | < 25 | 25 ≤ x < 35 | 35 ≤ x < 45 | 45 ≤ x < 55 | ≥ 55 |
| Rain (in/hr) | < 0.10 | 0.10 ≤ x < 0.25 | 0.25 ≤ x < 0.50 | 0.50 ≤ x ≤ 1.00 | > 1.00 |
| Snow (in/hr) | < 0.5 | 0.5 ≤ x < 1.0 | 1.0 ≤ x < 2.0 | 2.0 ≤ x ≤ 3.0 | > 3.0 |

### Load-based rules

| Sustained wind | Cargo weight | Result |
| --- | --- | --- |
| ≥ 55 mph | Any weight | No Travel |
| 45 ≤ wind < 55 mph | > 30,000 lbs | No Travel |
| 35 ≤ wind < 45 mph | > 40,000 lbs | At least Severe |

The weight comparisons are strict: exactly 30,000 lbs or 40,000 lbs does not trigger the corresponding escalation. Cargo weight is not gross vehicle weight and is not used as a substitute for physical HGV restrictions.

The highest applicable weather or load risk determines the checkpoint classification. Wind gusts are displayed as supplementary warnings; the assignment's wind thresholds use sustained wind speed. Missing required weather information is represented as **Unknown**, not Low risk.

### Checkpoints and weather matching

For a 112-mile route sampled every 25 miles, checkpoints occur at 0, 25, 50, 75, 100 and 112 miles. The final segment is 12 miles.

```text
checkpoint ETA = departure time + estimated elapsed driving time
```

Where valid route-step timing is unavailable, elapsed time is approximated from the fraction of the total road distance traveled. All API timestamps use UTC; journey-facing timestamps are displayed in the selected departure timezone.

Weather observations are matched to the checkpoint ETA rather than the request time. Instantaneous quantities such as wind and temperature are interpolated between hourly forecast values. Hourly rainfall and snowfall are matched to their accumulation windows. Rain and showers are converted from millimeters to inches, and snowfall from centimeters to inches.

### Segment and route risk

Each segment conservatively inherits the higher risk of its two endpoint checkpoints. Unknown segments are not treated as Low; a known No Travel endpoint takes precedence over an Unknown endpoint.

Risk mileage is calculated by summing the lengths of segments in each risk category. The average route risk is weighted by segment distance:

```text
average risk = sum(segment miles × segment risk score) / total segment miles
```

For example, a fully assessed 100-mile route with 25 Low miles, 25 Moderate miles and 50 Severe miles has an average risk of `(25 × 0 + 25 × 1 + 50 × 3) / 100 = 1.75`.

An incomplete route assessment is not represented as a complete low-risk average. Segment exposure is an estimate based on discrete forecast samples, not a measurement of every point along the road.

## Route recommendation

Routes with No Travel conditions or incomplete weather assessment are excluded from recommendation. All available routes remain visible for comparison, including excluded ones.

Eligible routes are ranked in the exact priority order specified by the assignment:

1. Fewest Severe-risk miles.
2. Fewest High-risk miles.
3. Lowest distance-weighted average risk.
4. Shortest estimated travel time.

Conceptually, this is an ascending lexicographic sort:

```python
ranking_key = (
    severe_miles,
    high_miles,
    average_risk,
    duration_seconds,
)
```

A later criterion is considered only when the earlier criteria are equal. A faster route therefore cannot outrank a route with fewer Severe miles merely because it saves time.

| Route | Severe miles | High miles | Average risk | Travel time |
| --- | ---: | ---: | ---: | ---: |
| Route 1 | 10 | 5 | 0.70 | 4h 00m |
| Route 2 | 0 | 20 | 0.90 | 4h 30m |
| Route 3 | 0 | 10 | 0.80 | 4h 45m |

In this illustrative example, Route 3 wins: Routes 2 and 3 tie on Severe miles, and Route 3 has fewer High miles. If all weather ranking metrics tie, travel time decides. If all four metrics tie, a deterministic tie-breaker is used.

The recommendation includes an explanation and a comparison with the fastest available route. If no route is eligible, the application displays a no-recommendation state rather than automatically selecting the fastest hazardous route.

A recommended route can still contain High or Severe conditions; it is the best eligible option under the model, not a declaration that it is safe.

## Weather corridor and forecast timeline

The optional corridor overlay provides a spatial view of forecasted weather risk around the candidate routes.

| Setting | Implementation |
| --- | --- |
| Corridor buffer | 15 miles |
| Initial sampling grid spacing | 20 miles, adjusted adaptively |
| Maximum sample points | 100 |
| Forecast range | Departure + 0 through 48 hours |
| Forecast frames | 49, inclusive of hour zero |
| Risk model | Same weather and load rules as route analysis |
| Missing forecasts | Unknown / null risk scores |

The route recommendation evaluates weather at each checkpoint's individual ETA. The heatmap instead shows the entire sampled corridor at one selected forecast time. Moving the slider updates the visualization locally and does not change the existing recommendation.

The Leaflet.heat layer is an approximate visualization: overlapping points and zoom-dependent intensity can distort apparent risk. Individual sample markers show the calculated categories and should be used for precise interpretation.

## Project structure

```text
trucksafe/
├── backend/
│   ├── config/
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── routes/
│   │   ├── services/
│   │   │   ├── geocoding_service.py
│   │   │   ├── routing_service.py
│   │   │   ├── checkpoint_service.py
│   │   │   ├── weather_service.py
│   │   │   ├── risk_service.py
│   │   │   ├── recommendation_service.py
│   │   │   ├── heatmap_service.py
│   │   │   └── analysis_service.py
│   │   ├── utils/
│   │   ├── tests/
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   │   ├── common/
│   │   │   ├── forms/
│   │   │   ├── layout/
│   │   │   ├── map/
│   │   │   ├── routes/
│   │   │   └── weather/
│   │   ├── constants/
│   │   ├── hooks/
│   │   ├── pages/
│   │   │   └── Dashboard.tsx
│   │   ├── providers/
│   │   ├── schemas/
│   │   ├── types/
│   │   ├── utils/
│   │   ├── App.tsx
│   │   ├── index.css
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

## Getting started

### Prerequisites

- Python compatible with the backend dependency versions (Python 3.12+ recommended; use the version supported by the repository's requirements).
- Node.js 22 and npm.
- PostgreSQL running locally or an accessible PostgreSQL instance.
- Git.
- An OpenRouteService API key from the [OpenRouteService developer portal](https://openrouteservice.org/).
- Internet access for routing, geocoding, weather forecasts and map tiles.

The project uses third-party API services rather than implementing a routing engine. Check their current quotas, geographic coverage, attribution and usage terms before hosting or using the application commercially. Open-Meteo's public free endpoint is intended for eligible non-commercial use.

### 1. Open the repository

Clone the repository using its GitHub clone URL, or open the downloaded source folder. Run the following commands from the repository root unless otherwise indicated.

### 2. Configure PostgreSQL

Connect using a PostgreSQL administrator account and run the following SQL once for a new local database:

```sql
CREATE USER trucksafe_user WITH PASSWORD 'choose-a-local-password';
CREATE DATABASE trucksafe_db OWNER trucksafe_user;
```

If you already created a database and user, reuse them instead. Ensure the configured user has permission to create tables in the database.

### 3. Configure and start Django

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On macOS or Linux, activate the environment with `source venv/bin/activate` instead.

Create `backend/.env` using the repository's `.env.example` if provided, or the following configuration:

```dotenv
DJANGO_SECRET_KEY=replace-with-a-generated-django-secret
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=trucksafe_db
DB_USER=trucksafe_user
DB_PASSWORD=choose-a-local-password
DB_HOST=localhost
DB_PORT=5432

CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

ORS_API_KEY=replace-with-your-ors-api-key
ORS_BASE_URL=https://api.heigit.org
OPEN_METEO_BASE_URL=https://api.open-meteo.com

EXTERNAL_API_TIMEOUT=30
CACHE_TIMEOUT=900
```

Generate a Django secret key locally with:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

If `requirements.txt` has not yet been generated in your local checkout, create it from the working backend virtual environment before publishing the repository. Do not commit the `.env` file or expose API keys in frontend variables.

Apply database migrations and start the backend:

```powershell
python manage.py migrate
python manage.py check
python manage.py runserver
```

Backend: `http://localhost:8000`

Health endpoint: `http://localhost:8000/api/health/`

### 4. Configure and start React

Open a second terminal from the repository root:

```powershell
cd frontend
npm ci
```

If no npm lockfile is available, use `npm install` and commit the generated lockfile before publishing.

Create `frontend/.env`:

```dotenv
VITE_API_BASE_URL=http://localhost:8000/api
```

Start the Vite development server:

```powershell
npm run dev
```

Frontend: [http://localhost:5173](http://localhost:5173)

Both servers must be running for the local application to work.

## Using TruckSafe

1. Open the dashboard and select the origin and destination from autocomplete results.
2. Enter a future departure date and time in the selected origin timezone.
3. Enter the actual cargo weight in pounds and choose a checkpoint interval.
4. Click **Analyze routes** to calculate weather exposure and compare available alternatives.
5. Review the recommendation, risk distribution, travel times and any exclusion reasons.
6. Select a route or checkpoint on the map to inspect weather and estimated arrival times.
7. Click **Load weather heatmap** and move the forecast slider to explore corridor conditions from departure through the next 48 hours.

For a sample journey, try Chicago, Illinois → Detroit, Michigan, using a departure approximately one hour in the future in `America/Chicago`, a cargo weight of 45,000 lbs and a 25-mile interval. Actual routes, travel times and weather risks depend on the provider responses and forecast at the time of the request.

## REST API

Local base URL: `http://localhost:8000/api`

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/health/` | Application and database health |
| GET | `/geocode/?query=Chicago&limit=5` | Location autocomplete |
| POST | `/routes/generate/` | Generate truck route alternatives |
| POST | `/routes/checkpoints/` | Generate checkpoints and ETAs |
| POST | `/routes/weather/` | Enrich checkpoints with weather forecasts |
| POST | `/routes/risk/` | Evaluate risks and return recommendations |
| POST | `/routes/recommend/` | Recommendation endpoint |
| POST | `/routes/analyze/` | Complete route analysis pipeline |
| POST | `/weather/corridor/` | Generate corridor risk forecast frames |

The route analysis endpoint is the primary API used by the dashboard. The intermediate endpoints are retained for debugging and independent verification.

### Example route analysis request

```http
POST /api/routes/analyze/
Content-Type: application/json
```

```json
{
  "origin": {
    "label": "Chicago, Illinois, USA",
    "latitude": 41.8781,
    "longitude": -87.6298
  },
  "destination": {
    "label": "Detroit, Michigan, USA",
    "latitude": 42.3314,
    "longitude": -83.0458
  },
  "departure_time": "2026-12-18T14:00:00Z",
  "load_weight_lbs": 45000,
  "checkpoint_interval_miles": 25
}
```

Replace the example departure with a current valid future UTC timestamp before sending the request. The backend validates the departure forecast window.

A runnable PowerShell example using a departure one hour from now:

```powershell
$body = @{
    origin = @{
        label = 'Chicago, Illinois, USA'
        latitude = 41.8781
        longitude = -87.6298
    }
    destination = @{
        label = 'Detroit, Michigan, USA'
        latitude = 42.3314
        longitude = -83.0458
    }
    departure_time = (Get-Date).ToUniversalTime().AddHours(1).ToString('o')
    load_weight_lbs = 45000
    checkpoint_interval_miles = 25
} | ConvertTo-Json -Depth 5

Invoke-RestMethod `
    -Uri 'http://localhost:8000/api/routes/analyze/' `
    -Method Post `
    -ContentType 'application/json' `
    -Body $body
```

The same analysis inputs can be sent to `/api/weather/corridor/` to retrieve the forecast overlay.

### Analysis response structure

| Field | Description |
| --- | --- |
| `origin`, `destination` | Submitted locations and coordinates |
| `departure_time` | Normalized departure timestamp |
| `checkpoint_interval_miles`, `load_weight_lbs` | Analysis configuration |
| `route_count`, `eligible_route_count` | Generated and eligible route counts |
| `recommended_route_id` | Recommended route identifier, or `null` |
| `routes` | Route geometry, checkpoints, weather, risk segments, summaries and per-route recommendation metadata |
| `recommendation` | Ranking status, criteria, explanation and fastest-route comparison |
| `warnings` | Data, routing and safety limitations |
| `metadata` | Analysis version, generation timestamp and processing duration |

The weather corridor response includes sample points, corridor geometry, frame timestamps, risk-score arrays and forecast coverage information. Each frame's risk-score array corresponds by index to the returned sample points.

## Testing and verification

Run backend tests from the activated virtual environment in `backend/`:

```powershell
python manage.py check
python -m pytest -v
```

Run frontend tests and quality checks from `frontend/`:

```powershell
npx vitest run
npm run build
npm run lint
```

The test strategy includes mocked provider responses and synthetic weather scenarios so that severe weather and tie-breaking logic can be verified independently of live forecasts.

Key acceptance scenarios:

- All wind, rainfall and snowfall threshold boundaries, including decimal values.
- Strict load thresholds at 30,000 and 40,000 lbs.
- Combined weather factors, No Travel conditions and missing forecasts.
- Checkpoint spacing, final partial segments, ETA matching and unit conversions.
- Distance-weighted risk summaries and all four recommendation priorities.
- Two-way and three-way weather ties, all-ineligible routes and fewer-than-three alternatives.
- Location validation, timezone aliases, UTC conversion and daylight-saving transitions.
- Map geometry, checkpoint popups, route selection, heatmap rendering and the 0–48-hour slider.
- External API failures, rate limits, loading states and responsive layouts.

For end-to-end verification, start both servers, analyze a journey, load the corridor and inspect browser console and network activity. Selecting routes and changing the forecast hour should not issue new analysis or weather-corridor API requests.

## Deployment

The application can be hosted using separate frontend, backend and PostgreSQL services. A planned deployment configuration is Vercel for the React frontend, Render for Django and Neon for PostgreSQL, subject to their current plan availability and terms.

For a production deployment:

- Configure the frontend with the hosted backend's `/api` URL and build the Vite `dist/` output.
- Set `DEBUG=False`, a strong secret key, explicit allowed hosts and the deployed frontend's CORS origin on the backend.
- Configure the managed database and run Django migrations.
- Run Django using a production WSGI server such as Gunicorn on a supported Linux host.
- Configure HTTPS, request timeouts, provider quota protection and production logging without exposing credentials.
- Run `python manage.py check --deploy`, the automated tests and a live end-to-end smoke test before sharing the application.

No public deployment URL is documented until a hosted instance has been verified.

## Limitations and future improvements

- **Route availability:** Three distinct routes cannot always be guaranteed. The app returns available alternatives and warnings rather than fabricating routes.
- **Forecast coverage:** Weather forecasts are limited by provider horizon and model availability. The current forecast window may not cover every arrival or corridor frame for journeys scheduled near the upper departure limit. Missing assessments are not assumed safe.
- **ETA estimates:** Travel times do not explicitly model rest stops, refuelling, weather delays or unexpected road closures.
- **Risk model:** The supplied thresholds are assignment-specific. They do not model vehicle dimensions, crosswind direction, road surface conditions, ice or every real-world trucking hazard.
- **Heatmap accuracy:** Density blending can change apparent intensity. A corridor-clipped risk raster or non-additive spatial overlay would provide a more faithful display.
- **Route snapshot consistency:** The optional corridor endpoint can regenerate routes after a cache expiry. A shared analysis snapshot identifier would guarantee that both views use identical route geometry.
- **Geospatial precision:** Frontend segment slicing approximates backend geodesic boundaries. Backend-generated segment geometry could improve consistency.
- **Production operation:** In-process caching, provider limits, total request time budgets and anonymous API access require review before large-scale public usage.

## External services and references

- [OpenRouteService](https://openrouteservice.org/) — routing and geocoding.
- [Open-Meteo API documentation](https://open-meteo.com/en/docs) — weather forecasts and weather variable definitions.
- [OpenStreetMap](https://www.openstreetmap.org/copyright) — basemap data and attribution.
- [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/) — public tile service usage requirements.
- [Leaflet](https://leafletjs.com/) and [Leaflet.heat](https://github.com/Leaflet/Leaflet.heat) — map visualization.

Third-party data and services remain subject to their respective licenses, attribution requirements and usage policies. API credentials are configured server-side and must not be committed to source control.

## Author

Goutam Sahu

