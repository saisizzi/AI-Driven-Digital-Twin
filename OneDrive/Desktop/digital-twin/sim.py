"""Physics-style simulator of the real machines. One tick = one operating hour."""
import random

class Machine:
    def __init__(self, mid, name, load=70, speed=100, cooling=70, wear=0.0, seed=None):
        self.id, self.name, self.wear = mid, name, wear
        self.load, self.speed, self.cooling = load, speed, cooling
        self.rng = random.Random(seed)

    def wear_rate(self):
        return 0.002 * (self.load/70)**3 * (self.speed/100)**1.5 * (1 + (70-self.cooling)/100)

    @property
    def failed(self):
        return self.wear >= 1

    def step(self):
        if not self.failed:
            self.wear = min(1, self.wear + self.wear_rate()*self.rng.uniform(.6, 1.4))
        g, on = self.rng.gauss, not self.failed
        return {"id": self.id, "load": self.load*on, "speed": self.speed*on, "cooling": self.cooling,
                "temperature": 45 + .3*self.load + 25*self.wear - .15*(self.cooling-70) + g(0, 1),
                "vibration": 1.5 + .02*self.speed + 5*self.wear**2 + g(0, .15),
                "current": 5 + .12*self.load + 4*self.wear + g(0, .3),
                "failed": self.failed}
