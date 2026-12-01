"""SIL test helpers: build the host harnesses once, drive them with scripted scenarios."""
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import pytest

SIL_DIR = Path(__file__).resolve().parent.parent
BUILD = SIL_DIR / "build"


@pytest.fixture(scope="session", autouse=True)
def build_harnesses():
    subprocess.run(["make", "-C", str(SIL_DIR), "all"], check=True)


@dataclass
class Result:
    events: list = field(default_factory=list)  # (tag, ms, payload)
    dumps: list = field(default_factory=list)

    def serial(self):
        """[(ms, line)] of everything the sketch wrote to Serial."""
        return [(ms, p) for t, ms, p in self.events if t == "SERIAL"]

    def serial_lines(self):
        return [p for _, p in self.serial()]

    def requests(self):
        """Fake-clock timestamps of every HTTP GET."""
        return [ms for t, ms, _ in self.events if t == "REQ"]

    def pin_writes(self, pin):
        return [(ms, int(p.split("|")[1])) for t, ms, p in self.events
                if t == "PIN" and int(p.split("|")[0]) == pin]


def _parse(stdout):
    res = Result()
    dump = None
    for line in stdout.splitlines():
        tag, ms, payload = line.split("|", 2)
        ms = int(ms)
        res.events.append((tag, ms, payload))
        if tag == "LCD":
            row, text = payload.split("|", 1)
            if row == "0":
                dump = {"levels": {}, "counts": {}, "time": ms}
                res.dumps.append(dump)
            dump["lcd%s" % row] = text
        elif tag == "LEVEL":
            pin, val = payload.split("|")
            dump["levels"][int(pin)] = int(val)
        elif tag == "COUNT":
            name, val = payload.split("|")
            dump["counts"][name] = int(val)
    return res


class Sim:
    """Builds a command script for one harness process and runs it."""

    def __init__(self, binary):
        self.binary = BUILD / binary
        self.cmds = []

    def cmd(self, *parts):
        self.cmds.append(" ".join(str(p) for p in parts))
        return self

    def setup(self): return self.cmd("setup")
    def run(self, ms): return self.cmd("run", ms)
    def until(self, ms): return self.cmd("until", ms)
    def ldr(self, v): return self.cmd("ldr", v)
    def dump(self): return self.cmd("dump")

    def http(self, code, body=""):
        if isinstance(body, dict):
            body = json.dumps(body, separators=(",", ":"))
        return self.cmd("http", code, body)

    def execute(self):
        proc = subprocess.run([str(self.binary)], input="\n".join(self.cmds) + "\n",
                              capture_output=True, text=True, timeout=60)
        assert proc.returncode == 0, proc.stderr
        return _parse(proc.stdout)


@pytest.fixture
def pulse():
    return Sim("pulse_sensor")


@pytest.fixture
def display():
    return Sim("display")


# --------------------------------------------------------------- scenarios
def flash(sim, width_ms=50, high=900, low=90):
    """One meter LED flash: LDR high for width_ms, then back to ambient."""
    sim.ldr(high).run(width_ms).ldr(low)


def pulse_train(sim, period_ms, count, width_ms=50, **kw):
    """`count` flashes `period_ms` apart (rising edge to rising edge)."""
    for _ in range(count):
        flash(sim, width_ms, **kw)
        sim.run(period_ms - width_ms)


def parse_csv(line):
    assert re.fullmatch(r"\d+;\d+;\d+\.\d{3};\d+\.\d{3}", line), line
    peak, pulses, avg, inst = line.split(";")
    return int(peak), int(pulses), float(avg), float(inst)


def api_json(price=3.5, green=0, yellow=1, red=0, avg_power=0.5, daily_cost=1.25, **extra):
    d = {"current_time": "2026-12-01 12:00:00", "current_price": price,
         "green_led": green, "yellow_led": yellow, "red_led": red,
         "power": avg_power, "avg_power": avg_power, "daily_cost": daily_cost}
    d.update(extra)
    return d
