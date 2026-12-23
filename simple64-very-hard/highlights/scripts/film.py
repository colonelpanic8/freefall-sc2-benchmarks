"""Edit the player-camera replay with excerpts from the timestamped conversation."""

import json
import os
import subprocess
from math import ceil
from pathlib import Path

os.umask(0o077)
os.chdir(Path(__file__).resolve().parent)

# Transcript time, role, verbatim excerpt, and selected ranges of game time.
cuts = [
    (
        235.69,
        "Skydive",
        "16 Marines engaging defenders at enemy ramp",
        [(235.72, 236.3), (239.6, 241.03), (244.55, 246.08)],
    ),
    (
        260.26,
        "Codex",
        "Check enemy ramp before committing more small groups.",
        [(260.35, 262.3), (267.56, 268.9), (271.77, 272.82)],
    ),
    (
        267.90,
        "Skydive",
        "Enemy ramp defended; regrouping instead of reinforcing small groups",
        [(294.74, 299.16)],
    ),
    (
        307.51,
        "Codex",
        "Rally all four Barracks to the gathering force west of enemy ramp.",
        [(308.48, 312.77)],
    ),
    (
        371.26,
        "Skydive",
        "Defenders massed at ramp; withdrawing to regroup",
        [(373.67, 375.52), (377.8, 379.02)],
    ),
    (
        407.34,
        "Codex",
        "With ~40 Marines attack-move together through ramp to (117,684).",
        [(407.42, 412.02)],
    ),
    (
        411.76,
        "Skydive",
        "38 Marines advancing together",
        [(414.91, 416.46), (418.54, 420.27)],
    ),
    (
        416.73,
        "Skydive",
        "Contact at ramp; defenders massed",
        [(421.53, 423.93), (425.23, 427.39), (432.0, 434.4)],
    ),
    (
        451.51,
        "Codex",
        "Eliminate defenders, workers, production and both Orbitals",
        [(452.21, 453.18), (457.21, 460.04)],
    ),
    (
        458.70,
        "Skydive",
        "Western Orbital destroyed; Marines attacking second",
        [(460.05, 462.82), (470.65, 473.87)],
    ),
    (
        473.79,
        "Skydive",
        "Southeast Orbital destroyed; clearing remaining structures",
        [(480.08, 482.9), (491.25, 494.22)],
    ),
    (
        497.94,
        "Codex",
        "Continue until visible result or session ends.",
        [(520.48, 522.82), (529.13, 530.52), (535.38, 535.46)],
    ),
]
transcript = Path("../tandem/conversation.txt").read_text()
metrics = json.loads(Path("../tandem/metrics.json").read_text())
assert metrics["result"] == "Victory" and metrics["settings"]["difficulty"] == 7
fps = 22.4
width = 1280
height = 960
# Game loop one corresponds to decoded frame zero.
frames = []
blocks = []
for time, role, message, segments in cuts:
    assert message in transcript.split(f"{time:.2f}  ", 1)[1].split("\n\n", 1)[0]
    assert segments[0][0] >= time
    first = len(frames)
    for lo, hi in segments:
        n = max(0, ceil(lo * fps) - 1)
        frames.extend(range(n, ceil(hi * fps) - 1))
    blocks.append((first / fps, len(frames) / fps, role, message, time))
assert frames == sorted(set(frames))
colour = {"Skydive": "#FFBF68", "Codex": "#76DBFF", "Victory": "#79E9B3"}


def ass_color(rgb):
    return "&H" + rgb[5:7] + rgb[3:5] + rgb[1:3] + "&"


def stamp(s):
    n = round(100 * s)
    return f"{n // 360000}:{n // 6000 % 60:02}:{n // 100 % 60:02}.{n % 100:02}"


def clock(t):
    i = round(t)
    return f"{i // 60}:{i % 60:02}"


ass = [
    r"""[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 960
ScaledBorderAndShadow: yes
WrapStyle: 2
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Base,Inter,36,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
]


def sub(lo, hi, content, layer=1):
    ass.append(f"Dialogue: {layer},{stamp(lo)},{stamp(hi)},Base,,0,0,0,,{content}\n")


def txt(
    lo, hi, x, y, text, size, color="#F6F8FA", font="Inter Medium", align=4, spacing=0
):
    style = rf"{{\pos({x},{y})\an{align}\fn{font}\fs{size}\c{ass_color(color)}\fsp{spacing}}}"
    sub(lo, hi, style + text)


def rect(lo, hi, x, y, w, h, color):
    style = rf"{{\an7\pos({x},{y})\p1\c{ass_color(color)}}}"
    sub(lo, hi, style + f"m 0 0 l {w} 0 {w} {h} 0 {h}", 0)


def split_line(text):
    words = text.split(" ")
    if len(text) <= 53:
        return [text]
    i = min(
        range(1, len(words)),
        key=lambda n: abs(len(" ".join(words[:n])) - len(text) / 2),
    )
    return [" ".join(words[:i]), " ".join(words[i:])]


duration = len(frames) / fps
end = duration + 3.65
txt(0, end, 32, 36, "StarCraft II", 37, font="Inter SemiBold")
rect(0, end, 233, 21, 2, 31, "#3B4352")
rect(0, end, 266, 29, 14, 14, "#FF5D61")
txt(0, end, 296, 36, "Codex + Skydive", 30, font="Inter SemiBold")
rect(0, end, 576, 29, 14, 14, "#5090FF")
txt(0, end, 606, 36, "Very Hard AI", 30, font="Inter SemiBold")
txt(0, end, 1090, 36, "REPLAY", 21, "#A8B5C3", "Inter SemiBold", 6, 2)
rect(0, end, 0, 790, width, 2, "#2F3846")
span = 0
for i, frame in enumerate(frames):
    if i + 1 == len(frames) or clock((frames[i + 1] + 1) / fps) != clock(
        (frame + 1) / fps
    ):
        txt(
            span,
            i / fps + 1 / fps,
            1245,
            36,
            clock((frame + 1) / fps),
            33,
            font="Hack",
            align=6,
        )
        span = (i + 1) / fps
for lo, hi, role, message, when in blocks:
    primary = colour[role]
    rect(lo, hi, 31, 818, 6, 111, primary)
    label = "CODEX   /   PLANNER" if role == "Codex" else "SKYDIVE   /   OPERATOR"
    txt(lo, hi, 59, 829, label, 25, primary, "Inter SemiBold", spacing=1.2)
    txt(lo, hi, 1246, 829, "MESSAGE   " + clock(when), 23, "#A9B8CA", "Hack", 6)
    lines = split_line(message)
    for n, line in enumerate(lines):
        txt(
            lo,
            hi,
            57,
            886 + (n - (len(lines) - 1) / 2) * 43,
            line,
            42 if len(line) <= 51 else 38,
        )
txt(duration, end, 1245, 36, clock(metrics["seconds"]), 33, font="Hack", align=6)
rect(duration, end, 31, 818, 6, 111, colour["Victory"])
txt(
    duration,
    end,
    59,
    829,
    "REPLAY RESULT",
    25,
    colour["Victory"],
    "Inter SemiBold",
    spacing=1.2,
)
txt(
    duration,
    end,
    55,
    888,
    "Victory in " + clock(metrics["seconds"]),
    57,
    font="Inter SemiBold",
)
txt(
    duration,
    end,
    1245,
    851,
    "Codex planned. Skydive drove the mouse and keyboard.",
    30,
    font="Inter Medium",
    align=6,
)
txt(
    duration,
    end,
    1245,
    894,
    "Screen only   /   "
    + str(metrics["window"]["inputs"])
    + " inputs   /   "
    + f"{metrics['window']['apm']:.1f}"
    + " input APM",
    27,
    "#B7C3D4",
    "Inter Medium",
    6,
)
Path("chat.ass").write_text("".join(ass))
ranges = []
for f in frames:
    if ranges and f == ranges[-1][1] + 1:
        ranges[-1][1] = f
    else:
        ranges.append([f, f])
print("Source frames selected", len(frames), "seconds", round(end, 2))
Path("edit-list.json").write_text(json.dumps(blocks, indent=2) + "\n")
select = "+".join(f"between(n,{a},{b})" for a, b in ranges)
filters = (
    f"[0:v]select='{select}',setpts=N*5/112/TB[main];"
    f"[1:v]select='{select}',setpts=N*5/112/TB,pad=164:164:2:2:0x637180[map];"
    f"[main][map]overlay=16:H-h-16:shortest=1,pad=1280:960:0:72:0x0F151F,"
    f"fps=30,tpad=stop_mode=clone:stop_duration=3.65,ass=chat.ass[v]"
)
Path("filters.txt").write_text(filters)
if __name__ == "__main__":
    args = [
        "ffmpeg",
        "-hide_banner",
        "-nostdin",
        "-nostats",
        "-loglevel",
        "info",
        "-y",
        "-threads",
        "3",
        "-i",
        "player-camera.mp4",
        "-threads",
        "1",
        "-i",
        "player-camera.minimap.mp4",
        "-filter_complex_threads",
        "3",
        "-filter_complex",
        filters,
        "-map",
        "[v]",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-threads",
        "4",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-map_metadata",
        "-1",
        "-movflags",
        "+faststart",
        "-metadata",
        "title=Codex and Skydive vs. Very Hard Terran | StarCraft II",
        "very-hard-win.mp4",
    ]
    subprocess.run(args, check=True)
