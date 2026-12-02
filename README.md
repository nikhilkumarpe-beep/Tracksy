# Tracksy

Tracksy is a team engineering prototype for comparing shipping options and monitoring demo shipments. The FastAPI application serves role-specific dashboards, provides REST endpoints, and uses SQLite for local data.

## What the demo covers

- Compare road, rail, air, and sea options using estimated cost, travel time, and CO₂.
- View seeded orders, vehicles, and tracking events from the admin, supplier, customer, and driver dashboards.
- Explore ETA estimates that combine distance, mode speed, traffic, weather, and a simulated historical factor.
- Inspect the API and its request schemas in the interactive OpenAPI documentation.

## Run locally

Use Python 3.11 and run these commands from the repository root.

```bash
git clone https://github.com/nikhilkumarpe-beep/Tracksy.git
cd Tracksy
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\Activate.ps1` in PowerShell. Then install and start:

```bash
python -m pip install -r requirements.txt
python run.py
```

Open [the local login page](http://localhost:8000/login) or [API documentation](http://localhost:8000/docs). The launcher uses the repository's SQLite demo database and seeds it if the default database file is missing.

| Role | Demo email |
| --- | --- |
| Admin | `admin@tracksy.io` |
| Supplier | `supplier@demo.com` |
| Customer | `customer@demo.com` |
| Driver | `driver@demo.com` |

All seeded accounts use `tracksy2024`. Run the demo on your own machine with synthetic data. The application has development defaults and shared demo credentials.

## Repository layout

| Path | Purpose |
| --- | --- |
| `run.py` | Local launcher |
| `app/main.py` | FastAPI application and dashboard routes |
| `app/routers/` | Authentication, orders, fleet, tracking, and alerts |
| `app/services/` | Routing, ETA, weather, traffic, and scheduling logic |
| `app/templates/` and `app/static/` | Dashboard UI and assets |
| `app/seed.py` | Synthetic demo data generation |

## Scope and limitations

Route comparisons use distance and mode assumptions. ETA calculation uses rules and a simulated historical adjustment. Treat the numbers as demo estimates. Optional API keys can be set in a local `.env` using the setting names in `app/config.py`.

This fork follows the [upstream Tracksy team repository](https://github.com/priyadharshiniep05/Tracksy).
