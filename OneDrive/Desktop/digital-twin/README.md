# AI-Driven Digital Twin for Predictive Operations

## Run (Python 3.10+, internet needed for the dashboard libraries)
    pip install -r requirements.txt
    uvicorn app:app
Open http://127.0.0.1:8000 (model training takes a short while at startup).

Optional MQTT: start a broker (e.g. Mosquitto), set the environment variable MQTT_HOST=localhost, run again.

## Flow
sim.py (machines) -> telemetry (MQTT or in-process) -> twin.py -> model.py -> app.py (API) -> dashboard

## Demo script
1. Show the four machines; the coolant pump degrades first.
2. Open it and show the sensor trends and failure risk.
3. Lower load and speed, press Simulate, compare life against output.
4. Apply the settings, or perform maintenance.
5. Download the CSV report.

## Honest limitations (say these in the viva)
- All data is synthetic, so accuracy does not transfer to a real plant.
- Wear is estimated by inverting the simulator's own temperature equation.
- What-if uses the known wear formula, not the ML model.
- RandomForest and a plain Python loop replace TensorFlow and SimPy (both were only "suggested").
- No login, database or Unity 3D view; history resets on restart.
