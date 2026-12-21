# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Capture a bounded, de-identified GPU stream for the isolated preview."""
import argparse
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import time

from backend.gpu_backends import GPUDevices, GPUManager
from backend.gpu_backends.api import Details, PanelSensors, Sample
from backend.system import process_name

FORMAT = "PanelScope GPU"
DRIVERS = {"amdgpu": "AMD", "nvidia": "NVIDIA", "i915": "Intel i915", "xe": "Intel Xe"}
ENGINES = {"gfx", "compute", "enc", "dec", "dma", "jpeg", "video", "enhance"}
MAX_BYTES = 4 * 1024**2
MAX_SAMPLES = 60
MAX_CARDS = 16
MAX_ROWS = 64
FLAGS = ("shared", "estimated", "ready")
LIMITS = dict(usage=100, used=2**53-1, total=2**53-1, temp=300, hot=300,
              memTemp=300, watts=100000, cap=100000, fan=100000,
              coreMHz=100000, memMHz=100000)


def require(condition):
    if not condition:
        raise ValueError("Invalid or unsupported PanelScope GPU recording")


def metric(value, maximum):
    return value is None or (type(value) in (int, float) and 0 <= value <= maximum and math.isfinite(value))


def validate_frame(frame, version):
    if frame is None:  # device offline
        return
    require(isinstance(frame, dict))
    fields = {*LIMITS, *FLAGS, "engines", "rows"}
    if "issue" in frame:
        require(version == 2 and frame["issue"] in ("gpu-permission", "gpu-details"))
        fields.add("issue")
    require(frame.keys() == fields)
    require(all(type(frame[k]) is bool for k in FLAGS))
    require(all(metric(frame[k], limit) for k, limit in LIMITS.items()))
    engines = frame["engines"]
    require(isinstance(engines, dict) and engines.keys() <= ENGINES)
    require(all(metric(value, 100) for value in engines.values()))
    rows = frame["rows"]
    require(isinstance(rows, list) and len(rows) <= MAX_ROWS)
    for row in rows:
        require(isinstance(row, list) and len(row) == (3 if version == 1 else 4))
        index, busy, memory = row[:3]
        ids = [index] if version == 1 else [index, row[3]]
        require(all(type(i) is int and 1 <= i <= MAX_ROWS * MAX_SAMPLES for i in ids))
        require(metric(busy, 100) and metric(memory, LIMITS["used"]))


def validate(data):
    require(isinstance(data, dict) and data.keys() == {"format", "version", "cards"})
    require(data["format"] == FORMAT and type(data["version"]) is int and data["version"] in (1, 2))
    cards = data["cards"]
    require(isinstance(cards, list) and 1 <= len(cards) <= MAX_CARDS)
    length = None
    for card in cards:
        require(isinstance(card, dict) and card.keys() == {"driver", "frames"})
        require(isinstance(card["driver"], str) and card["driver"] in DRIVERS)
        frames = card["frames"]
        require(isinstance(frames, list) and 1 <= len(frames) <= MAX_SAMPLES)
        require(length is None or len(frames) == length)
        length = len(frames)
        for frame in frames:
            validate_frame(frame, data["version"])
    return data


def load(path):
    if not path.is_file():
        raise ValueError("Expected a GPU recording file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES)
    try:
        return validate(json.loads(raw))
    except (ValueError, RecursionError) as error:
        raise ValueError("Invalid or unsupported PanelScope GPU recording") from error


def redact(snapshot, aliases, groups):
    if snapshot.get("unavailable"):
        return None
    frame = {key: snapshot[key] for key in (*LIMITS, *FLAGS)}
    if snapshot.get("issue"):
        frame["issue"] = snapshot["issue"]
    frame["engines"] = {key: value for key, value in snapshot["engines"] if key in ENGINES}
    rows = sorted(snapshot["rows"], key=lambda row: (row[2] or 0, row[3] or 0), reverse=True)
    # Both dictionaries live only during this recording. Names and PIDs
    # never enter the exported frame, even when several clients share a name.
    frame["rows"] = [[aliases.setdefault((pid, name), len(aliases)+1), busy, memory,
                      groups.setdefault(name, len(groups)+1)]
                     for name, pid, busy, memory in rows[:MAX_ROWS]]
    validate_frame(frame, 2)
    return frame


def record(pool, samples):
    if not pool.cards:
        raise ValueError("No supported GPU detected. Run ./install.sh --check")
    if len(pool.cards) > MAX_CARDS:
        raise ValueError("Too many GPUs for a recording")
    cards = [{"driver": manager.backend.driver, "frames": []} for manager in pool.cards.values()]
    aliases = [{} for _ in cards]
    groups = [{} for _ in cards]
    # Establish deltas, including the asynchronous Intel client scan.
    for tick in range(-2, samples):
        started = time.monotonic()
        pool.tick()
        for index, key in enumerate(pool.cards):
            snapshot = pool.snapshot("gpu:"+key, process_name)
            if tick >= 0:
                cards[index]["frames"].append(redact(snapshot, aliases[index], groups[index]))
        if tick < samples-1:
            time.sleep(max(0, 1 - (time.monotonic() - started)))
    return validate(dict(format=FORMAT, version=2, cards=cards))


def save(data, output):
    raw = (json.dumps(validate(data), allow_nan=False, separators=(",", ":"))+"\n").encode()
    require(len(raw) <= MAX_BYTES)
    if output is None:
        Path("build").mkdir(exist_ok=True)
        stream = NamedTemporaryFile(dir="build", prefix="gpu-", suffix=".json", delete=False)
        output = Path(stream.name)
    else:
        stream = os.fdopen(os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb")
    with stream:
        stream.write(raw)
    return output.absolute()


class ReplayCard:
    def __init__(self, card):
        self.driver = card["driver"]
        self.name = DRIVERS[self.driver] + " GPU"
        self.frames = card["frames"]
        self.index = -1

    def reset(self):
        # A gap resets GPUManager history but playback must keep advancing.
        pass

    def sample(self):
        self.index = (self.index + 1) % len(self.frames)
        self.frame = f = self.frames[self.index]
        if f is None:
            return None
        return Sample(self.name, f["usage"], f["used"], f["total"], f["temp"],
                      f["watts"], f["shared"], f["estimated"])

    def panel_sensors(self):
        f = self.frame
        return PanelSensors(f["hot"], f["fan"], f["coreMHz"])

    def details(self, process_name):
        f = self.frame
        # v1 had no application ID. Keep its per-client labels unchanged.
        rows = [(process_name(row[3] if len(row) == 4 else row[0]), *row[:3]) for row in f["rows"]]
        return Details(rows=rows, engines=list(f["engines"].items()), ready=f["ready"],
                       hot=f["hot"], mem_temp=f["memTemp"], cap=f["cap"], fan=f["fan"],
                       core_mhz=f["coreMHz"], mem_mhz=f["memMHz"], issue=f.get("issue", ""))


class Replay:
    """Use the production history and wire format without accessing local hardware."""
    def __init__(self, data, device):
        self.gpu = GPUDevices({str(i): GPUManager(ReplayCard(card))
                               for i, card in enumerate(data["cards"])}, str(device))

        # Start with one complete pass so even the first preview shows the trend.
        for _ in data["cards"][0]["frames"]:
            self.gpu.tick()

    def tick(self):
        self.gpu.tick()

    def snapshot(self, mode):
        return self.gpu.snapshot(mode, lambda i: f"Client {i}")

    def close(self):
        self.gpu.close()


def main():
    parser = argparse.ArgumentParser(prog="./dev.sh gpu-capture",
                                     description="Save GPU readings with synthetic client IDs locally")
    parser.add_argument("--samples", type=int, default=10, help="1 to 60 one-second samples per card")
    parser.add_argument("--output", type=Path, help="new JSON file (default: unique name in build/)")
    args = parser.parse_args()
    if not 1 <= args.samples <= MAX_SAMPLES:
        parser.error("expected 1 to 60 samples")
    if args.output and args.output.exists():
        parser.error("Output already exists. Choose a new file.")
    pool = GPUDevices.system()
    try:
        data = record(pool, args.samples)
        dest = save(data, args.output)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    finally:
        pool.close()
    print(dest)
    for index, card in enumerate(data["cards"]):
        print(f"--device {index}  {DRIVERS[card['driver']]}")


if __name__ == "__main__":
    main()
