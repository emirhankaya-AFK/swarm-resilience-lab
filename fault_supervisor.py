"""Simulation-only latched command interlock for motor, sensor and heartbeat faults."""
import math

class Supervisor:
    def __init__(self,timeout=.35):
        if not math.isfinite(timeout) or timeout<=0:raise ValueError("Invalid timeout")
        self.timeout=timeout
        self.sensor_time=None;self.heartbeat_time=None;self.motor_ok=False
        self.latched=True;self.reason="startup"
    def sensor(self,now):self.sensor_time=now
    def heartbeat(self,now):self.heartbeat_time=now
    def motor(self,ok):self.motor_ok=ok is True
    def faults(self,now):
        if not math.isfinite(now):return ["invalid_clock"]
        def fresh(t):return t is not None and math.isfinite(t) and 0<=now-t<=self.timeout
        return (["motor"] if not self.motor_ok else [])+(["sensor"] if not fresh(self.sensor_time) else [])+(["communication"] if not fresh(self.heartbeat_time) else [])
    def reset(self,now):
        if self.faults(now):return False
        self.latched=False;self.reason=None
        return True
    def command(self,now,v,w):
        faults=self.faults(now)
        if faults:
            if not self.latched:self.reason=faults[0]
            self.latched=True
        if not math.isfinite(v) or not math.isfinite(w):
            self.latched=True;self.reason="invalid_command"
        if self.latched:return (0.,0.)
        return (max(-.36,min(.36,v)),max(-1.25,min(1.25,w)))
