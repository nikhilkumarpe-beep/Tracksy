# Tracksy

Tracksy is a final-year engineering project for comparing freight estimates, booking shipments and tracking orders. Its supplier portal connects a browser-based planner to a FastAPI backend and a SQLite database.

![Supplier portal after booking a Bengaluru to Chennai shipment](docs/shipment-demo.png)

## Open in a browser

[Start a Tracksy Codespace](https://codespaces.new/nikhilkumarpe-beep/Tracksy). Sign in to GitHub, create the codespace, and wait for setup. In **Ports**, open **Tracksy (8000)** in your browser. Each workspace has its own demo shipments. GitHub account quotas apply.

## Run locally
On Windows, install Python 3.12 and double-click **Start-Tracksy.cmd** in the extracted repository. It prepares the environment, starts the server and opens the login page.


Use Python 3.11 or 3.12. From a terminal:

```sh
git clone https://github.com/nikhilkumarpe-beep/Tracksy.git
cd Tracksy
python -m venv .venv
```

Activate with `source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\Activate.ps1` in Windows PowerShell.

```sh
python -m pip install -r requirements.txt
python run.py
```

Keep the terminal running. If port 8000 is busy, use `python run.py --port 8010` and open port 8010 instead.

Open http://127.0.0.1:8000/login and click **Supplier Login**. Open **New Order** at `/supplier/new-order`. Select Bengaluru, Chennai, Road and 500 kg. Click **Calculate quote**, then **Confirm shipment**. Copy the tracking ID into `/track/YOUR_ID`. API documentation is available at `/docs`.

The local launcher seeds four demo roles and sample orders on first run. Demo passwords are public. Use synthetic data. The default signing key changes on restart unless you configure SECRET_KEY.

## How the estimate works

The server calculates great-circle distance between hub coordinates. For each selected freight mode it uses a speed, a fixed charge per kilometre, a weight-distance tariff and a CO₂ factor per tonne-kilometre. Both the quote and the booking call the same pricing method. Changing a form field clears the previous quote.

For the default 500 kg Bengaluru–Chennai shipment, the road estimate is **290.17 km, $174.34, 4.5 hours and 13.93 kg CO₂**. The duration is a baseline. The tracking ETA also uses simulated traffic and weather adjustments. Actual carrier prices, road distances, mode availability and timetables need external data.

## Engineering walkthrough

- `run.py` starts the local demo. The active application lives under `app/`.
- `app/templates/supplier/new_order.html` and `app/static/js/planner.js` implement the supplier workflow.
- `app/services/route_optimizer.py` calculates estimates. `app/routers/orders.py` handles validation, role-scoped queries and persistence.
- `app/routers/tracking.py` serves public tracking by tracking ID.
- Run `python -m unittest discover -s tests -v` for isolated API regression tests. They seed a temporary database.
- Admin, driver and disruption features are demonstration modules. Public deployment requires further work on tracking-event authorization, WebSocket access, database migrations and concurrency.
