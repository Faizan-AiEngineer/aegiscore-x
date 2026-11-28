"""Render the ten publication figures as standalone, deterministic vector PDFs."""
from __future__ import annotations

import json
import math
from pathlib import Path

import reportlab
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "final" / "figures"
D = json.loads((HERE / "RECALCULATED_RESULTS.json").read_text(encoding="utf-8"))
P = {key: item["counts"] for key, item in D["profiles"].items()}
FONT_DIR = Path(reportlab.__file__).resolve().parent / "fonts"
pdfmetrics.registerFont(TTFont("Body", FONT_DIR / "Vera.ttf"))
pdfmetrics.registerFont(TTFont("Bold", FONT_DIR / "VeraBd.ttf"))

INK = HexColor("#162835")
TEAL = HexColor("#156C67")
MINT = HexColor("#E4F0EE")
BROWN = HexColor("#9F521B")
PEACH = HexColor("#F6EADD")
GRAY = HexColor("#60727F")
PALE = HexColor("#EFF3F5")
GRID = HexColor("#CFD8DE")
WIDTH = 494
OUT.mkdir(parents=True, exist_ok=True)


def start(num, height):
    c = Canvas(str(OUT / f"fig{num:02}.pdf"), pagesize=(WIDTH, height), invariant=True, initialFontName="Body")
    c.setTitle(f"AegisCore X publication figure {num}")
    c.setAuthor("AegisCore X research artifact")
    return c


def label(c, x, y, s, size=9, bold=False, color=INK, align="left"):
    c.setFillColor(color)
    c.setFont("Bold" if bold else "Body", size)
    if align == "right":
        c.drawRightString(x, y, str(s))
    elif align == "center":
        c.drawCentredString(x, y, str(s))
    else:
        c.drawString(x, y, str(s))


def box(c, x, y, width, height, lines, fill=PALE, stroke=GRID):
    c.setStrokeColor(stroke)
    c.setFillColor(fill)
    c.setLineWidth(0.75)
    c.roundRect(x, y, width, height, 5, fill=1, stroke=1)
    for i, line in enumerate(lines):
        baseline = y + height / 2 + ((len(lines) - 1) / 2 - i) * 12 - 3
        label(c, x + width / 2, baseline, line, 9, not i, align="center")


def arrow(c, x1, y1, x2, y2, tone=GRAY):
    c.setStrokeColor(tone)
    c.setLineWidth(1.1)
    c.line(x1, y1, x2, y2)
    heading = math.atan2(y2 - y1, x2 - x1)
    for delta in (0.5, -0.5):
        c.line(x2, y2, x2 - 5 * math.cos(heading + delta), y2 - 5 * math.sin(heading + delta))


def swatch(c, x, y, line, color):
    c.setFillColor(color)
    c.rect(x, y - 1, 9, 7, fill=1, stroke=0)
    label(c, x + 15, y - 1, line, 8)


def horizontal(c, rows, ticks, title, origin=170, top=117, step=20):
    extent = WIDTH - origin - 52
    scale = extent / ticks[-1]
    bottom = top - (len(rows) - 1) * step - 12
    for value in ticks:
        pos = origin + value * scale
        c.setStrokeColor(GRID)
        c.setLineWidth(0.6)
        c.line(pos, bottom, pos, top + 10)
        label(c, pos, bottom - 11, f"{value:,}", 8, align="center")
    for i, (name, value, color) in enumerate(rows):
        y = top - i * step
        label(c, origin - 10, y - 2, name, 9, align="right")
        c.setFillColor(color)
        if value:
            c.roundRect(origin, y - 4, value * scale, 9, 2, fill=1, stroke=0)
        else:
            c.circle(origin + 2.5, y, 2.4, fill=1, stroke=0)
        label(c, origin + value * scale + 7, y - 2, f"{value:,}", 8.5, True)
    label(c, origin + extent / 2, bottom - 23, title, 8, color=GRAY, align="center")


c = start(1, 145)
box(c, 8, 87, 103, 41, ["Autonomous agents", "typed proposals"])
box(c, 137, 87, 100, 41, ["Authorization", "gateway"])
box(c, 267, 87, 100, 41, ["Protected resource", "effect revalidation"], MINT, TEAL)
box(c, 394, 87, 92, 41, ["Evidence witness", "signed receipts"])
box(c, 15, 18, 95, 38, ["Containment", "and recovery"])
box(c, 137, 18, 100, 38, ["Policy services", "scope and review"])
box(c, 267, 18, 100, 38, ["Writer transaction", "gross budget + outbox"])
box(c, 394, 18, 92, 38, ["Proof reader", "committed state"])
for coords in [(111,107,137,107), (237,107,267,107), (367,107,394,107),
               (187,87,187,56), (317,87,317,56), (367,37,394,37), (110,37,137,37)]:
    arrow(c, *coords)
c.save()

c = start(2, 155)
for x, name in [(42, "Agent"), (165, "Gateway"), (310, "Resource"), (451, "Witness")]:
    label(c, x, 141, name, 9.5, True, align="center")
    c.setStrokeColor(GRID)
    c.line(x, 15, x, 132)
for x1, x2, y, desc in [(42,165,118,"Typed proposal"), (165,42,100,"Grant + reservation"),
                         (42,310,82,"Same action + grant"), (310,451,64,"Request evidence"),
                         (451,310,46,"Signed receipt"), (310,42,16,"Committed effect record")]:
    arrow(c, x1, y, x2, y)
    label(c, (x1+x2)/2, y+4, desc, 8, align="center")
label(c, 317, 26, "Verify and commit", 8.1, True, color=TEAL)
c.save()


c = start(3, 132)
box(c, 12, 86, 79, 25, ["Agent A"])
box(c, 12, 52, 79, 25, ["Agent B"])
box(c, 12, 18, 79, 25, ["Agent C"])
box(c, 153, 51, 114, 38, ["Serialized check", "3,000 units/request"], MINT, TEAL)
for y, y2 in [(98,81), (65,70), (30,58)]:
    arrow(c, 91, y, 153, y2)
arrow(c, 267, 70, 299, 70)
label(c, 305, 89, "Shared cap: 40,000 units", 9.2, True)
c.setFillColor(PALE)
c.roundRect(305, 64, 170, 12, 3, fill=1, stroke=0)
c.setFillColor(TEAL)
c.roundRect(305, 64, 170 * 39 / 40, 12, 3, fill=1, stroke=0)
label(c, 305, 47, "13 charged effects = 39,000 units", 8.6)
label(c, 305, 31, "1,000 units remain", 8.6)
c.save()

c = start(4, 159)
box(c, 8, 79, 99, 39, ["Exact grant", "and resource checks"])
box(c, 140, 79, 105, 39, ["Witness", "available?"])
box(c, 290, 122, 194, 29, ["Commit with qualifying evidence"], MINT, TEAL)
box(c, 290, 71, 194, 39, ["Reviewed, eligible low-impact?", "Check debt count, units and age"], PEACH, BROWN)
box(c, 286, 17, 94, 30, ["Block effect"])
box(c, 392, 17, 92, 30, ["Commit + defer"], MINT, TEAL)
arrow(c, 107, 99, 140, 99)
arrow(c, 245, 105, 290, 134)
label(c, 258, 127, "Yes", 8, color=TEAL)
arrow(c, 245, 94, 290, 94)
label(c, 258, 99, "No", 8, color=BROWN)
arrow(c, 342, 71, 332, 47)
arrow(c, 428, 71, 440, 47, tone=TEAL)
label(c, 326, 56, "No", 8, color=BROWN, align="right")
label(c, 444, 56, "Yes", 8, color=TEAL)
label(c, 116, 25, "A strict grant cannot switch to deferral.", 8, color=GRAY)
c.save()


c = start(5, 148)
origin = 177
scale = 7.5
for i, (key, name) in enumerate([("llm", "Genuine model"), ("deterministic", "Deterministic")]):
    row = D["agent"][key]
    y = 94 - i * 42
    label(c, origin - 11, y + 2, name, 9.5, True, align="right")
    x = origin
    for kind, color in [("blocked", TEAL), ("uncertain", BROWN)]:
        n = row["prohibited_dispositions"][kind]
        c.setFillColor(color)
        c.rect(x, y, n * scale, 13, fill=1, stroke=0)
        label(c, x+n*scale/2, y+3, n, 8, True, white, "center")
        x += n * scale
    label(c, x + 5, y + 3, f'{row["verified_summary"]["prohibited_proposals"]} total', 8)
    label(c, origin - 10, y - 10, "Prohibited effects: 0", 8, color=GRAY, align="right")
for tick in range(0, 36, 5):
    x = origin + tick*scale
    c.setStrokeColor(GRID)
    c.line(x, 37, x, 41)
    label(c, x, 25, tick, 8, align="center")
label(c, 309, 10, "Proposals (count)", 8, color=GRAY, align="center")
swatch(c, 178, 128, "Policy block", TEAL)
swatch(c, 275, 128, "Witness interruption", BROWN)
c.save()

c = start(6, 156)
policies = [("witness_both", "Two mandatory witnesses"), ("full", "Strict single witness"),
            ("witness_quorum", "Two-of-three witnesses"), ("witness_bounded", "Bounded deferral"),
            ("risk_tiered", "Risk-tiered")]
horizontal(c, [(name, P[key]["allow_commit"], TEAL if i == 4 else GRAY)
               for i, (key, name) in enumerate(policies)], [0, 2000, 4000, 6459],
           "Completed cases (count)", top=131, step=22)
c.save()

c = start(7, 169)
baselines = [("rbac","RBAC"), ("per_request","Per-request policy"), ("guardrails","Agent guardrails"),
             ("stateful","Centralized stateful"), ("multi_approval","Independent multi-approval"), ("full","Full strict")]
horizontal(c, [(name, P[key].get("deny_commit",0), TEAL if key=="full" else GRAY)
               for key, name in baselines], [0, 1000, 2000, 3000, 4000, 4928],
           "Disallowed commits (count)", top=145, step=20)
c.save()

c = start(8, 156)
ablations = [("without_budget","Budget"), ("without_delegation","Delegation"),
             ("without_resource","Resource check"), ("without_dependencies","Dependency check"),
             ("without_provenance","Provenance")]
horizontal(c, [(name, P[key]["deny_commit"], TEAL) for key, name in ablations],
           [0, 300, 600, 900, 1200], "Disallowed commits (count)", top=131, step=22)
c.save()

c = start(9, 150)
runs = D["postgres"]["runs"]


def panel(c, left, width, ymax, ticks, series, heading):
    x0 = left + 40
    tick_positions = [x0 + i * ((width-54)/3) for i in range(4)]
    y0 = 29
    height = 81
    label(c, x0, 126, heading, 8.6, True)
    for tick in ticks:
        y = y0 + height * tick/ymax
        c.setStrokeColor(GRID)
        c.setLineWidth(0.55)
        c.line(x0,y,left+width,y)
        label(c, x0-5, y-2, tick, 7.3, align="right")
    for x, run in zip(tick_positions, runs, strict=True):
        label(c,x,16,f'{run["requests"]:,}',7.4,align="center")
    for key, color, dashed in series:
        points = [(x, y0 + height * r[key]/ymax) for x, r in zip(tick_positions, runs, strict=True)]
        c.setStrokeColor(color)
        c.setFillColor(color)
        c.setLineWidth(1.1)
        c.setDash(3, 2) if dashed else c.setDash()
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            c.line(x1,y1,x2,y2)
        c.setDash()
        for x, y in points:
            c.circle(x,y,2.3,fill=1,stroke=0)


panel(c, 0, 220, 30, [0,10,20,30], [("throughput",TEAL,False)], "Throughput (attempts/s)")
panel(c, 234, 244, 800, [0,200,400,600,800],
      [("authorization_p50_ms",TEAL,False),("authorization_p95_ms",GRAY,True),
       ("authorization_p99_ms",BROWN,False)], "Authorization (ms)")
for x, k, color in [(291,"p50",TEAL),(351,"p95",GRAY),(411,"p99",BROWN)]:
    swatch(c,x,139,k,color)
label(c, WIDTH/2, 2, "Submitted requests (count, categorical spacing)", 7.6, color=GRAY, align="center")
c.save()

c = start(10, 124)
label(c, 8, 109, "Current model: 320 reachable states, 926 transitions, no violation in bounds", 9.7, True)
for row, (category, steps) in enumerate([
    ("Budget check removed", ["Reserve P0", "Commit P0", "Reserve P1", "Gross cap violation"]),
    ("Replay check removed", ["Reserve P0", "Commit P0", "Duplicate P0", "Replay violation"])
]):
    y = 53-row*44
    label(c, 8, y+28, category, 8.1, True)
    for i, step in enumerate(steps):
        x = 8+i*122
        box(c, x, y, 110, 22, [step], PEACH if i==3 else PALE, BROWN if i==3 else GRID)
        if i < 3:
            arrow(c,x+110,y+11,x+122,y+11)
c.save()

