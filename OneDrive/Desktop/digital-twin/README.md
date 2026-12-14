# ForgeTwin — AI-Driven Digital Twin for Predictive Operations

ForgeTwin is a software-only manufacturing operations demonstration. It mirrors four simulated factory assets, streams synthetic telemetry to their digital twins, estimates equipment health and remaining useful life, and lets an operator compare virtual operating scenarios before optionally applying changed setpoints to the simulator.

> **Demonstration, not a production safety system.** All telemetry and model data are synthetic. Predictions are not validated for real equipment and must not be used to make safety-critical or maintenance decisions.

## What it includes

- **Plant overview:** responsive dashboard with live asset status, fleet health, production totals, and downtime/maintenance summaries.
- **Equipment twins:** synchronized sensor readings and recent temperature, vibration, and current trends for four example assets.
- **Predictive maintenance:** a Random Forest regressor estimates remaining useful life (RUL); the dashboard also shows an estimated 48-hour failure risk and maintenance guidance.
- **What-if workbench:** compares estimated time to failure and next-week output for proposed load, speed, and cooling settings. A separate action applies the selected settings to the simulated asset.
- **Maintenance action:** records a service intervention and resets the simulator's estimated wear for the selected asset.
- **Operations report:** cumulative per-asset metrics with CSV download.
- **Optional MQTT input:** use a broker to transport simulator telemetry instead of the in-process path.

## Run locally

Requirements: Python 3.10 or newer. The dashboard loads React and fonts from CDNs, so internet access is needed to fetch those assets. The API and simulation run locally.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Model training happens at application startup and may take a short time. The simulator advances one machine hour per second; restart the server to reset its counters and simulated history.

## Operating the demo

1. Start the server and wait for the asset fleet to synchronize.
2. Select an asset card to inspect its current state, recent sensor trends, predicted useful life, and maintenance guidance.
3. Use the What-if workbench sliders and **Run simulation** to compare scenario life and output with current settings. This is a virtual estimate and does not change the live machine.
4. Choose **Apply settings** only when you want to change the simulator's operating setpoints.
5. Choose **Record maintenance** to reset the simulated asset wear and increment its service count.
6. Export a CSV snapshot from Operations report.

## Architecture

```text
sim.py ── synthetic sensor readings ──┬── in-process ingest ──┐
                                      └── optional MQTT ─────┤
                                                            v
                                                     twin.py (state/history)
                                                            |
                                      model.py (RUL estimate) |
                                                            v
                                        app.py (FastAPI API + dashboard)
                                                            |
                                                   static/index.html
```

- `sim.py` models wear accumulation and produces temperature, vibration, current, load, speed, cooling, and failure readings. One simulator tick represents one operating hour.
- `twin.py` stores a bounded recent history per asset, accumulates session counters, derives an estimated health score, and creates virtual what-if estimates.
- `model.py` generates synthetic run-to-failure training samples and fits a scikit-learn `RandomForestRegressor` at startup.
- `app.py` provides the API, starts the simulation loop, optionally connects to MQTT, and serves the dashboard.
- `static/index.html` contains the responsive dashboard UI and its client-side charts.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Serve the dashboard |
| `GET` | `/api/state` | Get current asset states, model validation MAE, and MQTT connection mode |
| `POST` | `/api/whatif/{machine_id}` | Estimate current and proposed scenario outcomes without applying changes |
| `POST` | `/api/settings/{machine_id}` | Apply load, speed, and cooling settings to the simulator |
| `POST` | `/api/service/{machine_id}` | Record maintenance and reset simulated wear |
| `GET` | `/api/report.csv` | Download a snapshot of fleet metrics |

Settings requests accept JSON shaped like `{"load": 70, "speed": 100, "cooling": 70}`. The API validates load from 30–100, speed from 50–130, and cooling from 30–100.

## Optional MQTT telemetry

Install the requirements, start a reachable MQTT broker, and set its host before starting the API:

```powershell
$env:MQTT_HOST = "localhost"
$env:MQTT_PORT = "1883"
python -m uvicorn app:app
```

The simulator publishes to `factory/{machine_id}/telemetry`; the application subscribes to `factory/+/telemetry`. With no `MQTT_HOST`, the same readings are ingested directly in-process. Use a broker only in a trusted local/demo environment; this example does not configure authentication or TLS.

## Model, assumptions, and limitations

- The model is trained at startup on synthetic simulator runs, not on historical plant data. Startup training time and results can vary with the installed library versions.
- The displayed validation MAE is measured on generated runs held out from training; it is not evidence of real-world accuracy.
- The model takes averages from a recent sensor window and predicts RUL in hours, capped at 500. Failure risk is the share of Random Forest trees predicting fewer than 48 remaining hours; it is a model-derived estimate, not a calibrated probability.
- The twin estimates hidden wear by inverting the simulator's temperature equation. Sensor noise and simulator assumptions affect this score.
- What-if results use the simulator's known wear-rate formula rather than the trained ML model. They assume a 168-hour planning horizon and estimate output from load and speed.
- The application has no database, authentication, durable history, physical PLC integration, calibrated engineering units, or 3D rendering. Session metrics reset at restart.
- The project uses a plain Python simulation loop and scikit-learn Random Forest; SimPy and TensorFlow/PyTorch are not required.

## Sensible next steps for a real deployment

Collect approved historical sensor and maintenance data; validate model performance with time-based, equipment-specific splits; calibrate risk thresholds with reliability engineers; persist telemetry and maintenance events; add authenticated users, audit logs, broker TLS/credentials, alerting, and role-based permissions; and integrate with plant systems only through reviewed, read-only interfaces first.
