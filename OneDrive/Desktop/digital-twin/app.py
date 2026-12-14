import asyncio, csv, io, json, os, threading
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from model import train
from sim import Machine
from twin import Twin

machines = {m.id: m for m in [
    Machine("cnc", "CNC milling machine", 72, 100, 70, .15),
    Machine("press", "Hydraulic press", 85, 105, 60, .55),
    Machine("conveyor", "Conveyor motor", 60, 90, 75, .05),
    Machine("pump", "Coolant pump", 80, 110, 55, .80)]}
twins = {i: Twin(i, m.name) for i, m in machines.items()}
lock = threading.Lock()
model, mae = train()
client = None

def ingest(reading):
    with lock:
        twins[reading["id"]].sync(reading)

def connect_mqtt(host):
    import paho.mqtt.client as mqtt
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.on_connect = lambda c, *_: c.subscribe("factory/+/telemetry")
    c.on_message = lambda c, u, msg: ingest(json.loads(msg.payload))
    c.connect(host, int(os.getenv("MQTT_PORT", 1883)))
    c.loop_start()
    return c

def emit(m):
    r = m.step()
    if client:
        client.publish(f"factory/{m.id}/telemetry", json.dumps(r))
    else:
        ingest(r)

def tick():
    for m in machines.values():
        emit(m)

async def run():
    while True:
        tick()
        await asyncio.sleep(1)

@asynccontextmanager
async def lifespan(app):
    global client
    if os.getenv("MQTT_HOST"):
        client = connect_mqtt(os.environ["MQTT_HOST"])
    task = asyncio.create_task(run())
    yield
    task.cancel()
    if client:
        client.loop_stop()

app = FastAPI(lifespan=lifespan)

class Settings(BaseModel):
    load: float = Field(ge=30, le=100)
    speed: float = Field(ge=50, le=130)
    cooling: float = Field(ge=30, le=100)

def get(mid):
    if mid not in twins:
        raise HTTPException(404, "Unknown machine")
    return machines[mid], twins[mid]

def states():
    with lock:
        return [s for t in twins.values() if (s := t.state(model))]

@app.get("/")
def home():
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))

@app.get("/api/state")
def state():
    return {"machines": states(), "mae": mae, "mqtt": bool(client)}

@app.post("/api/whatif/{mid}")
def whatif(mid: str, s: Settings):
    m, t = get(mid)
    with lock:
        if not t.history:
            raise HTTPException(409, "Twin is still syncing")
        return {"current": t.what_if(m.load, m.speed, m.cooling),
                "scenario": t.what_if(s.load, s.speed, s.cooling)}

@app.post("/api/settings/{mid}")
def apply(mid: str, s: Settings):
    m, t = get(mid)
    m.load, m.speed, m.cooling = s.load, s.speed, s.cooling
    with lock:
        t.history.clear()
    emit(m)
    return {"ok": True}

@app.post("/api/service/{mid}")
def service(mid: str):
    m, t = get(mid)
    m.wear = 0
    with lock:
        t.services += 1
        t.history.clear()
    emit(m)
    return {"ok": True}

@app.get("/api/report.csv")
def report():
    keys = ["name", "status", "health", "rul", "risk", "hours", "downtime", "services", "output"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, keys, extrasaction="ignore")
    w.writeheader()
    w.writerows(states())
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=plant_report.csv"})
