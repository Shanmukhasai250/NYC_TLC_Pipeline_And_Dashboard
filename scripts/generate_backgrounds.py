import os

OUTPUT_DIR = "dashboard_backgrounds"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def esc(s: str) -> str:
    return s.replace("&", "&amp;")


def street_ghost_layer() -> str:
    # Low-opacity Manhattan-style avenue/street lines so the canvas feels rooted in NYC transit
    lines = []
    for x in range(120, 1920, 220):
        lines.append(
            f'<line x1="{x}" y1="86" x2="{x+140}" y2="1080" '
            f'stroke="#F7B801" stroke-opacity="0.03" stroke-width="1"/>'
        )
    for y in range(160, 1080, 150):
        lines.append(
            f'<line x1="0" y1="{y}" x2="1920" y2="{y-35}" '
            f'stroke="#F5F2EA" stroke-opacity="0.025" stroke-width="1"/>'
        )
    return f'<g id="nyc-street-ghost">{"".join(lines)}</g>'


def medallion_stamp(x: int, y: int, r: int = 18) -> str:
    return f"""
    <circle cx="{x}" cy="{y}" r="{r}" stroke="#F7B801" stroke-opacity="0.35" stroke-width="1.2" fill="none"/>
    <circle cx="{x}" cy="{y}" r="{r-5}" stroke="#F7B801" stroke-opacity="0.18" stroke-width="1" stroke-dasharray="3 3" fill="none"/>
    <line x1="{x-r+4}" y1="{y}" x2="{x+r-4}" y2="{y}" stroke="#F7B801" stroke-opacity="0.25" stroke-width="1"/>
    """


def top_chrome(title: str, subtitle: str, active_idx: int) -> str:
    tabs = ["Demand & Peak Hours", "Borough Heatmap", "Top Corridors", "Tolls & Tips"]
    tab_svg = []
    tx = 1230
    for i, label in enumerate(tabs):
        w = 175 if i == 0 else 155
        is_act = i == active_idx
        bg = f'<rect x="{tx}" y="22" width="{w}" height="36" rx="3" fill="#121210"/>' if is_act else ""
        underline = f'<rect x="{tx}" y="62" width="{w}" height="3" fill="#121210"/>' if is_act else ""
        txt_col = "#F7B801" if is_act else "#121210"
        wt = "700" if is_act else "600"
        tab_svg.append(
            f'{bg}{underline}<text x="{tx + w/2:.1f}" y="45" text-anchor="middle" fill="{txt_col}" '
            f'font-family="Segoe UI, Inter, sans-serif" font-size="12.5" font-weight="{wt}">{esc(label)}</text>'
        )
        tx += w + 8

    checks = []
    for cx in range(0, 1920, 32):
        checks.append(f'<rect x="{cx}" y="80" width="16" height="6" fill="#121210"/>')
        checks.append(f'<rect x="{cx+16}" y="80" width="16" height="6" fill="#F7B801"/>')

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg width="1920" height="1080" viewBox="0 0 1920 1080" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="1920" height="1080" fill="#121210"/>
  {street_ghost_layer()}

  <!-- NYC Yellow Cab Header Band -->
  <rect x="0" y="0" width="1920" height="80" fill="#F7B801"/>
  {''.join(checks)}

  <!-- Medallion Brand -->
  <rect x="40" y="22" width="48" height="36" rx="3" fill="#121210"/>
  <rect x="43" y="25" width="42" height="30" rx="2" stroke="#F7B801" stroke-width="1" fill="none"/>
  <text x="64" y="45" text-anchor="middle" fill="#F7B801" font-family="Segoe UI, Inter, sans-serif" font-size="13" font-weight="800">TLC</text>
  <text x="102" y="39" fill="#121210" font-family="Segoe UI, Inter, sans-serif" font-size="18" font-weight="800">NYC Yellow Taxi Mobility</text>
  <text x="102" y="57" fill="#3B2F00" font-family="Segoe UI, Inter, sans-serif" font-size="11.5" font-weight="600">{esc(title)}  ·  {esc(subtitle)}</text>

  {''.join(tab_svg)}
"""


def section(x: int, y: int, w: int, h: int, title: str, right_note: str = "", corner_gold: bool = False) -> str:
    note = (
        f'<text x="{x+w-20}" y="{y+30}" text-anchor="end" fill="#8C897F" '
        f'font-family="Segoe UI, Inter, sans-serif" font-size="11.5">{esc(right_note)}</text>'
        if right_note else ""
    )
    gold_tick = (
        f'<line x1="{x}" y1="{y}" x2="{x+44}" y2="{y}" stroke="#F7B801" stroke-width="2.5"/>'
        if corner_gold else ""
    )
    return f"""
    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#181714" fill-opacity="0.94" stroke="#2D2B24" stroke-width="1"/>
    {gold_tick}
    <text x="{x+20}" y="{y+30}" fill="#F5F2EA" font-family="Segoe UI, Inter, sans-serif" font-size="14" font-weight="600">{esc(title)}</text>
    {note}
    <line x1="{x+20}" y1="{y+44}" x2="{x+w-20}" y2="{y+44}" stroke="#2D2B24" stroke-width="1"/>
    """


def kpi_ticker(y: int = 108) -> str:
    # Open fare-meter strip: bottom yellow rule per metric, no heavy outer box
    labels = ["Total Trips", "Total Revenue", "Average Fare", "Congestion Fees", "Month Filter"]
    xs = [40, 416, 792, 1168, 1544]
    ws = [356, 356, 356, 356, 336]
    parts = []
    for i, (lx, w, lbl) in enumerate(zip(xs, ws, labels)):
        if i > 0:
            parts.append(f'<line x1="{lx-10}" y1="{y+12}" x2="{lx-10}" y2="{y+94}" stroke="#2D2B24" stroke-width="1"/>')
        parts.append(
            f'<text x="{lx+8}" y="{y+26}" fill="#A8A395" font-family="Segoe UI, Inter, sans-serif" '
            f'font-size="12" font-weight="500">{esc(lbl)}</text>'
        )
        rule_col = "#F7B801" if i < 4 else "#2BB6A8"
        parts.append(f'<line x1="{lx+8}" y1="{y+100}" x2="{lx+w-16}" y2="{y+100}" stroke="{rule_col}" stroke-width="2"/>')
    return "".join(parts)


def build_p1() -> str:
    body = (
        kpi_ticker(108)
        + section(40, 234, 1210, 806, "Hourly Pickup Demand by Borough", "24-hour distribution", corner_gold=True)
        + medallion_stamp(1214, 268, 15)
        + section(1270, 234, 610, 392, "Peak Hour by Borough", "Highest volume hour & rank")
        + section(1270, 646, 610, 394, "Daily Revenue & Trip Volume", "Selected month trend")
        + "</svg>"
    )
    return top_chrome("Demand & Peak Hours", "Hourly pickup rhythm across NYC boroughs", 0) + body


def build_p2() -> str:
    # Subtle transit-line color markers on the left edge of the heatmap frame
    lane_colors = ["#F7B801", "#2BB6A8", "#6B9AC4", "#E07A5F", "#A8A395"]
    lanes = "".join(
        f'<rect x="40" y="{282 + i*96}" width="5" height="64" fill="{col}" fill-opacity="0.7"/>'
        for i, col in enumerate(lane_colors)
    )
    body = (
        section(40, 112, 1840, 74, "Filter Bar", "Month & Borough")
        + section(40, 206, 1840, 560, "Demand Heatmap by Borough and Hour", "Conditional intensity across 24 hours", corner_gold=True)
        + lanes
        + section(40, 786, 600, 254, "Top Borough")
        + section(660, 786, 600, 254, "Peak Pickup Hour")
        + section(1280, 786, 600, 254, "Highest Hourly Trips")
        + "</svg>"
    )
    return top_chrome("Borough Heatmap", "Peak windows compared across all boroughs", 1) + body


def build_p3() -> str:
    connector = (
        '<path d="M 1200 560 L 1220 560" stroke="#F7B801" stroke-width="2"/>'
        '<circle cx="1220" cy="560" r="3.5" fill="#F7B801"/>'
    )
    body = (
        section(40, 112, 1160, 928, "Fare vs. Distance by Borough", "Bubble size represents trips", corner_gold=True)
        + medallion_stamp(1164, 146, 15)
        + section(1220, 112, 660, 112, "Corridor Filters", "Month & Pickup Borough")
        + section(1220, 244, 660, 796, "Top Zone-to-Zone Corridors", "Ranked by revenue per trip & total revenue")
        + connector
        + "</svg>"
    )
    return top_chrome("Top Corridors", "Long-haul airport runs vs. short local trips", 2) + body


def build_p4() -> str:
    cbd_brackets = (
        '<line x1="40" y1="244" x2="40" y2="278" stroke="#F7B801" stroke-width="3"/>'
        '<line x1="948" y1="244" x2="948" y2="278" stroke="#F7B801" stroke-width="3"/>'
        '<line x1="968" y1="564" x2="968" y2="598" stroke="#2BB6A8" stroke-width="3"/>'
    )
    body = (
        section(40, 112, 908, 112, "Filters", "Month & Congestion Flag")
        + section(968, 112, 912, 112, "Meter Data Note", "Cash tips are not recorded on taxi fare meters")
        + section(40, 244, 908, 796, "Congestion vs. Non-Congestion Trips", "Trips, average fare & surcharge revenue", corner_gold=True)
        + section(968, 244, 912, 796, "Payment Methods & Tipping Behavior", "Card tip % vs. cash meter records")
        + cbd_brackets
        + "</svg>"
    )
    return top_chrome("Tolls & Tips", "CBD congestion surcharge and payment audit", 3) + body


outputs = {
    "bg_01_city_clock.svg":      build_p1(),
    "bg_02_borough_matrix.svg":  build_p2(),
    "bg_03_corridors.svg":       build_p3(),
    "bg_04_congestion_tips.svg": build_p4(),
}

for name, content in outputs.items():
    path = os.path.join(OUTPUT_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Wrote:", path)
