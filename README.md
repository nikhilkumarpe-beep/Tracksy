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
- Admin, driver and disruption features are demonstration modules. Tracking updates require an active driver assigned to the shipment. Fleet data, alerts, simulation and analytics require an administrator. Public deployment still requires a migration plan, load testing and a review of customer data access.

## Verify a local setup

From the repository root, run `python -m unittest discover -s tests -v`. The suite seeds a temporary SQLite database and checks that a quote matches the saved booking, invalid cargo inputs are rejected, order details require login, customer deliveries open, an unknown tracking ID returns 404, and the database responds to the readiness check.

With Tracksy running, open `http://127.0.0.1:8000/health/ready` to check the running server and its database. A successful response is `{"status":"ready"}`. Use the port printed by the launcher if you changed it.

## Freight decision lab

On the login page or shipment desk, choose **Open decision lab** (or **Explore the freight decision lab**). Pin the default 20% urgent scenario, increase the deadline, and scrub the arrival replay to compare the new plan against the pinned cost and emissions.

For a standalone demo, open `app/static/lab/index.html` directly in a browser. To deploy this demo on a static host, publish **app/static/lab** as the site root with no build command. The self-contained page needs no API credentials, external scripts or database. The operational booking backend stays separate and retains the deployment considerations above.

[Research references and model assumptions](docs/REFERENCES.md)

The included `render.yaml` publishes the lab as a static site on Render. Connect the repository as a Blueprint and review the proposed service before applying. To take a simulated allocation into the local application, sign in as a supplier or administrator, open the lab from the shipment desk, and choose a recommended leg to prefill the booking form. **Export decision** downloads the inputs, alternatives and pinned baseline as JSON.

### Start a clean server

Direct Uvicorn and Docker startup use a clean database by default. The local launcher explicitly enables the demo. Keep the two databases separate. If an existing container was running a demo, use the demo command below with its existing volume. Never remove that volume just to get past a startup check.

For a private staging instance, supply a persistent random `SECRET_KEY` through your secret manager. Generate it once with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. With that variable exported in your shell, run

```sh
docker build -t tracksy .
docker run --rm -e SECRET_KEY -p 127.0.0.1:8000:8000 -v tracksy-staging:/var/lib/tracksy tracksy
```

Check `/health/ready` for HTTP 200 and confirm that `/login` has no demo shortcuts. Startup refuses a missing or short key and databases containing the bundled demo accounts. Public registration creates customers only. Staff accounts require separate provisioning. Keep this single-worker SQLite instance private. Simulations are disabled outside demo mode. To roll back, stop the container and start the previously tested image with the same key and a compatible database backup.

The admin map polls `GET /api/tracking/positions` every five seconds while enabled. The authenticated event stream remains at `/api/tracking/live`. The old browser-to-browser WebSocket relay is disabled. New tracking links use 32 hexadecimal characters. Existing links still work. Anyone with the link can see the reported location, so share it only with the intended recipient.

### Package the complete demo

With Docker installed, run from the repository root:

```sh
docker build -t tracksy-demo .
docker run --rm -e TRACKSY_DEMO=true -p 127.0.0.1:8000:8000 -v tracksy-data:/var/lib/tracksy tracksy-demo
```

Open http://127.0.0.1:8000/login. The volume persists shipments across restarts. The container runs as an unprivileged user and checks database connectivity at `/health/ready`. Use this single-worker image for a private demonstration. For an externally accessible demo of the full backend, place it behind authenticated ingress and TLS. The bundled accounts, sample scheduler and SQLite database are for demonstration workloads.

### Compare before booking

After a successful quote, choose **Compare all modes**. Rank returned estimates by cost, duration or emissions. Selecting another mode refreshes the quote before confirmation. Editing shipment details clears the comparison. The estimates do not verify carrier availability. Run `python tests/check_comparison.py` with Playwright and Chromium to exercise the planner with simulated API responses.

Set any combination of budget, maximum transit hours and CO₂ limits. Exact matches count. If the selected mode falls outside the results, choose a matching estimate or clear the limits before booking. Limits apply to this comparison only. Selecting a mode requests a fresh quote and closes the comparison, so review the updated estimate before confirming.
