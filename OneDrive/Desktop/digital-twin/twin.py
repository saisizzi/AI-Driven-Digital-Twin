"""Digital twin: mirrors a machine using ONLY its telemetry."""
from collections import deque
from model import predict, WINDOW
from sim import Machine

class Twin:
    def __init__(self, mid, name):
        self.id, self.name = mid, name
        self.history = deque(maxlen=120)
        self.hours = self.downtime = self.services = 0
        self.output = 0.0

    def sync(self, r):
        self.history.append(r)
        self.hours += 1
        self.downtime += r["failed"]
        self.output += r["load"]*r["speed"]/7000

    def window(self):
        return list(self.history)[-WINDOW:]

    def wear(self):
        """Estimate hidden wear by inverting the temperature equation."""
        w = self.window()
        est = sum((r["temperature"] - 45 - .3*r["load"] + .15*(r["cooling"]-70))/25 for r in w)/len(w)
        return max(0, min(1, est))

    def state(self, model):
        if not self.history:
            return None
        last = self.history[-1]
        rul, risk = predict(model, self.window())
        if last["failed"]:
            status, advice, rul, risk = "Failed", "Stop and repair now", 0, 1
        elif len(self.history) < WINDOW:
            status, advice = "Syncing", "Collecting data"
        elif rul < 48 or risk > .5:
            status, advice = "Critical", "Service within this shift"
        elif rul < 150:
            status, advice = "Warning", "Plan maintenance this week"
        else:
            status, advice = "Healthy", "No action needed"
        return {"id": self.id, "name": self.name, "status": status, "advice": advice,
                "rul": round(rul), "risk": round(risk*100),
                "health": 0 if last["failed"] else round(100*(1-self.wear())),
                "latest": last, "history": list(self.history)[-60:],
                "hours": self.hours, "downtime": self.downtime,
                "services": self.services, "output": round(self.output)}

    def what_if(self, load, speed, cooling, horizon=168):
        """Run a virtual copy forward. The real machine is not touched."""
        m = Machine("v", "virtual", load, speed, cooling, wear=self.wear())
        rate, left = m.wear_rate(), 1 - m.wear
        life = left/rate if rate > 0 else 9999
        run = min(horizon, life)
        return {"hours_to_failure": round(life), "week_output": round(run*load*speed/7000),
                "fails_this_week": life < horizon}
