"""Render architecture.svg's workflow as a PNG suitable for form uploads."""

from PIL import Image, ImageDraw, ImageFont


OUT = "artifacts/architecture.png"
WIDTH, HEIGHT = 1600, 1050
image = Image.new("RGB", (WIDTH, HEIGHT), "#f7fafc")
draw = ImageDraw.Draw(image)
font = ImageFont.truetype("arial.ttf", 22)
small = ImageFont.truetype("arial.ttf", 17)
title = ImageFont.truetype("arialbd.ttf", 34)

draw.text((WIDTH // 2, 30), "ResearchMind — Agentic Research Workflow", fill="#17324d", font=title, anchor="mt")

palette = {"mint": "#e5f4f2", "blue": "#d7e9f7", "gold": "#fff0d9", "violet": "#e8e2f5", "rose": "#fde7e4"}


def box(bounds, heading, detail="", color="mint"):
    x0, y0, x1, y1 = bounds
    draw.rounded_rectangle(bounds, radius=18, fill=palette[color], outline="#417b83", width=3)
    draw.text(((x0 + x1) / 2, y0 + 16), heading, fill="#17324d", font=font, anchor="mt", align="center")
    if detail:
        draw.text(((x0 + x1) / 2, y0 + 53), detail, fill="#36566a", font=small, anchor="mt", align="center")


def arrow(points, dashed=False):
    color = "#496273"
    if dashed:
        for start, end in zip(points, points[1:]):
            x0, y0 = start
            x1, y1 = end
            steps = max(abs(x1 - x0), abs(y1 - y0)) // 14 + 1
            for i in range(0, steps, 2):
                a, b = i / steps, min(i + 1, steps) / steps
                draw.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a,
                           x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=color, width=3)
    else:
        draw.line(points, fill=color, width=3, joint="curve")
    x0, y0 = points[-2]
    x1, y1 = points[-1]
    import math
    angle = math.atan2(y1 - y0, x1 - x0)
    size = 13
    left = (x1 - size * math.cos(angle - .5), y1 - size * math.sin(angle - .5))
    right = (x1 - size * math.cos(angle + .5), y1 - size * math.sin(angle + .5))
    draw.polygon([(x1, y1), left, right], fill=color)


box((610, 95, 990, 165), "User research topic")
box((610, 205, 990, 275), "Streamlit UI", "planning trace • report • JSON log", "mint")
box((555, 325, 1045, 420), "LangGraph orchestrator", "plans and routes the next action", "blue")
box((70, 505, 430, 590), "Search agent", "MCP tool: web_search", "gold")
box((480, 505, 840, 590), "Reader agent", "MCP tool: scrape_url", "gold")
box((870, 505, 1230, 590), "Writer chain", "drafts / revises report", "violet")
box((1270, 505, 1530, 590), "Structured critic", "approve / revise", "violet")
box((180, 700, 720, 795), "Custom MCP server", "Tavily search • public page scraping", "mint")
box((880, 700, 1370, 795), "Final research report", "Markdown report + downloadable JSON trace", "blue")
box((390, 900, 1210, 980), "Optional demo: inject timeout → retry once → continue or report error", color="rose")

arrow([(800, 165), (800, 205)])
arrow([(800, 275), (800, 325)])
arrow([(690, 420), (250, 505)])
arrow([(760, 420), (660, 505)])
arrow([(875, 420), (1050, 505)])
arrow([(390, 590), (500, 700)])
arrow([(500, 700), (390, 590)])
arrow([(660, 590), (680, 700)])
arrow([(680, 700), (660, 590)])
arrow([(250, 505), (650, 420)])
arrow([(660, 505), (750, 420)])
arrow([(1230, 548), (1270, 548)])
arrow([(1400, 590), (1300, 700)])
arrow([(1400, 505), (1510, 450), (1510, 365), (1045, 365)])
arrow([(1050, 590), (1080, 700)])
arrow([(1120, 795), (950, 900)])
arrow([(800, 900), (800, 420)], dashed=True)
arrow([(1370, 750), (1500, 750), (1500, 238), (990, 238)])

draw.text((380, 645), "tool calls / results", fill="#496273", font=small)
draw.text((1420, 465), "revise / research", fill="#496273", font=small)
draw.text((1350, 280), "report + trace", fill="#496273", font=small)
image.save(OUT, optimize=True)
print(f"Wrote {OUT}")
