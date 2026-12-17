#!/usr/bin/env python3
"""Literal mouse and key batches for the private viewer. No game state is read here."""

import fcntl
import json
import os
import re
import subprocess as sp
import sys
from pathlib import Path
from time import monotonic, sleep, time

base = Path(__file__).resolve().parent / "sol"
os.umask(0o077)


def parse(args):
    out = []
    while args:
        op = args.pop(0)
        if op in ("c", "r", "d"):
            count = 4 if op == "d" else 2
            coords = [int(n) for n in args[:count]]
            if len(coords) != count or any(
                not 0 <= v < (1280 if i % 2 == 0 else 720) for i, v in enumerate(coords)
            ):
                raise ValueError("Expected x y inside 1280x720")
            args = args[count:]
            out.append(("drag" if op == "d" else "click", op, coords))
        elif op == "k":
            if not args or not re.fullmatch(
                r"(?:(?:shift|ctrl|alt)\+)*(?:[a-z0-9]|F[12]|Escape|Tab|space|Left|Right|Up|Down)",
                args[0],
            ):
                raise ValueError("Expected k and one hotkey")
            out.append(("press", args.pop(0), []))
        else:
            raise ValueError(
                f"Use c x y, r x y, d x y x y, or k name. Unknown input {op!r}"
            )
    return out


def invoke(*args):
    return sp.check_output(args, text=True, timeout=6).strip()


def ready():
    if (base / "done").exists():
        return False
    try:
        focus = invoke("xdotool", "getactivewindow")
        return (
            int(invoke("xdotool", "getwindowpid", focus)) == target["pid"]
            and invoke("xdotool", "getwindowname", focus) == "Starcraft Viewer"
            and invoke("xdotool", "getdisplaygeometry") == "1280 720"
        )
    except (ValueError, sp.SubprocessError):
        return False


def write(kind, **fields):
    with (base / "ui.jsonl").open("a") as f:
        print(
            json.dumps(dict(ts=time(), clock=monotonic(), kind=kind, **fields)), file=f
        )


def main():
    global target
    target = json.loads((base / "player.json").read_text())
    status = json.loads(
        invoke("agent-workspace-linux", "workspace", "status", "--id", target["id"])
    )
    if not (
        status.get("ready")
        and status["id"] == target["id"]
        and status["display"] == target["display"]
        and Path(status["xauthority_path"]).is_file()
        and status["width"] == 1280
        and status["height"] == 720
    ):
        raise SystemExit("Private display unavailable")
    os.environ.update(DISPLAY=status["display"], XAUTHORITY=status["xauthority_path"])
    os.environ.pop("WAYLAND_DISPLAY", None)
    args = sys.argv[1:]
    begin = args[:1] == ["go"]
    actions = parse(args[1:] if begin else args)
    startup = base / "started.json"
    if not ready():
        print("END — viewer closed")
        return
    if begin:
        if startup.exists():
            raise SystemExit("Match already running")
        invoke("xdotool", "key", "--delay", "18", "Pause")
        start = {"ts": time(), "clock": monotonic()}
        tmp = startup.with_suffix(".tmp")
        tmp.write_text(json.dumps(start))
        tmp.replace(startup)
        write("start")
        sleep(0.11)
    if not startup.exists() and actions:
        raise SystemExit("Use go to begin.")
    start = json.loads(startup.read_text()) if startup.exists() else None
    for kind, name, pts in actions:
        if not ready() or monotonic() - start["clock"] >= target["seconds"]:
            print("END — viewer closed or time elapsed")
            return
        xy = list(map(str, pts))
        if kind == "press":
            invoke("xdotool", "key", "--delay", "18", name)
        elif kind == "click":
            invoke(
                "xdotool",
                "mousemove",
                *xy,
                "click",
                "--delay",
                "12",
                "1" if name == "c" else "3",
            )
        else:
            invoke(
                "xdotool",
                "mousemove",
                *xy[:2],
                "mousedown",
                "1",
                "sleep",
                ".047",
                "mousemove",
                *xy[2:],
                "sleep",
                ".04",
                "mouseup",
                "1",
            )
        write(kind, key=name, points=pts)
        sleep(0.15)
    if actions:
        sleep(0.075)
    if not ready():
        print("END — viewer closed")
        return
    shot = base / "screen.png"
    invoke("maim", "-m", "1", str(shot))
    write("observation")
    print(f"{monotonic() - start['clock']:.1f}s" if start else "READY")


if __name__ == "__main__":
    base.mkdir(exist_ok=True)
    with (base / "input.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        main()
