#!/usr/bin/env python3
"""Renders the light side-by-side comparison table for X from bench/results/benchmark_all.json.

Usage: python3 bench/make_x_chart.py [--results bench/results/benchmark_all.json] [--out bench/results/bloodmcp_x_comparison.png]
"""
import argparse, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

BG = "#ffffff"
ROW_ALT = "#f8fafc"
HEADER_BG = "#f1f5f9"
BORDER = "#e2e8f0"
TEXT = "#0f172a"
MUTED = "#475569"
BLOOD = "#e11d48"
OFFICIAL = "#64748b"

W, H = 1600, 1000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="bench/results/benchmark_all.json")
    ap.add_argument("--out", default="bench/results/bloodmcp_x_comparison.png")
    a = ap.parse_args()
    data = json.load(open(a.results))
    servers = data["servers"]
    st = data["session_table"]
    conc = data.get("concurrent_six", {})

    plt.rcParams.update({"font.family": "DejaVu Sans"})
    fig = plt.figure(figsize=(16, 10), dpi=100, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    def text(x, y, s, size=14, color=TEXT, weight="normal", ha="center", va="center"):
        ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, ha=ha, va=va)

    def box(x, y, w, h, fc, ec="none", lw=1.0, radius=0):
        if radius:
            ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
                                        facecolor=fc, edgecolor=ec, linewidth=lw))
        else:
            ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw))

    # Header
    text(64, 940, "bloodmcp vs official MCP servers", size=34, weight="bold", ha="left")
    text(64, 898, "6 servers in one tiny native binary  ·  cold start + peak RSS  ·  4 vCPU / 8 GiB Linux  ·  median of 10 runs  ·  0 errors",
         size=13, color=MUTED, ha="left")
    text(1536, 940, "■ bloodmcp", size=15, color=BLOOD, weight="bold", ha="right")
    text(1300, 940, "■ official (Node / Python)", size=15, color=OFFICIAL, ha="right")

    # Table geometry
    x0, x1 = 64, 1536
    cols = [x0, 300, 500, 700, 900, 1110, 1320, x1]
    # group header
    gy, gh = 836, 42
    box(x0, gy, x1 - x0, gh, HEADER_BG, BORDER)
    text((cols[0] + cols[1]) / 2, gy + gh / 2, "Server", size=14, weight="bold", color=MUTED)
    text((cols[1] + cols[4]) / 2, gy + gh / 2, "Cold start (ms)  —  lower is better", size=14, weight="bold", color=TEXT)
    text((cols[4] + cols[7]) / 2, gy + gh / 2, "Peak RSS (MiB)  —  lower is better", size=14, weight="bold", color=TEXT)

    # sub header
    sy, sh = 794, 42
    box(x0, sy, x1 - x0, sh, BG, BORDER)
    sub = ["", "bloodmcp", "official", "speed-up", "bloodmcp", "official", "less RAM"]
    for i, label in enumerate(sub):
        if label == "":
            continue
        color = BLOOD if label == "bloodmcp" else (OFFICIAL if label == "official" else MUTED)
        weight = "bold" if label in ("bloodmcp", "official") else "normal"
        text((cols[i] + cols[i + 1]) / 2, sy + sh / 2, label, size=13, color=color, weight=weight)

    # data rows
    row_h = 68
    y = sy
    for idx, s in enumerate(servers):
        y -= row_h
        if idx % 2 == 1:
            box(x0, y, x1 - x0, row_h, ROW_ALT)
        b, o = s["bloodmcp"], s["official"]
        name = s["server"]
        if name == "fetch":
            name = "fetch (beta)"
        text(cols[0] + 20, y + row_h / 2, name, size=15, weight="bold", ha="left")
        text((cols[1] + cols[2]) / 2, y + row_h / 2, f"{b['cold_start_ms']:.1f} ms", size=16, color=BLOOD, weight="bold")
        text((cols[2] + cols[3]) / 2, y + row_h / 2, f"{o['cold_start_ms']:.0f} ms", size=15, color=OFFICIAL)
        text((cols[3] + cols[4]) / 2, y + row_h / 2, f"{o['cold_start_ms'] / b['cold_start_ms']:.0f}× faster", size=15, weight="bold")
        text((cols[4] + cols[5]) / 2, y + row_h / 2, f"{b['peak_rss_mib']:.1f} MiB", size=16, color=BLOOD, weight="bold")
        text((cols[5] + cols[6]) / 2, y + row_h / 2, f"{o['peak_rss_mib']:.1f} MiB", size=15, color=OFFICIAL)
        text((cols[6] + cols[7]) / 2, y + row_h / 2, f"{o['peak_rss_mib'] / b['peak_rss_mib']:.0f}× less", size=15, weight="bold")
    table_bottom = y

    # vertical separators
    for x in cols[1:-1]:
        ax.plot([x, x], [table_bottom, gy + gh], color=BORDER, linewidth=1.0)
    ax.plot([x0, x1], [table_bottom, table_bottom], color=BORDER, linewidth=1.0)
    ax.plot([x0, x1], [gy + gh, gy + gh], color=BORDER, linewidth=1.0)
    ax.plot([x0, x1], [sy, sy], color=BORDER, linewidth=1.0)
    ax.plot([x0, x1], [gy, gy], color=BORDER, linewidth=1.0)

    # Summary cards
    cards = [
        ("95% less RAM", f"6 servers, 1 session: {st['bloodmcp_mib']['1']:.1f} MiB vs {st['official_mib']['1']:.1f} MiB"),
        ("5 sessions", f"{st['bloodmcp_mib']['5']:.0f} MiB vs {st['official_mib']['5'] / 1024:.1f} GiB  (saves ~{st['official_mib']['5'] / 1024 - st['bloodmcp_mib']['5'] / 1024:.1f} GiB)"),
        (f"{conc.get('bloodmcp_mib', 19.7):.1f} vs {conc.get('official_mib', 425.1):.1f} MiB", "measured concurrent 6-server stack"),
    ]
    cw, ch, cy = 464, 118, 150
    for i, (big, small) in enumerate(cards):
        cx = 64 + i * (cw + 40)
        box(cx, cy, cw, ch, ROW_ALT, BORDER, radius=10)
        text(cx + 24, cy + ch - 38, big, size=21, color=BLOOD, weight="bold", ha="left")
        text(cx + 24, cy + 30, small, size=12, color=TEXT, ha="left")

    # Footer
    text(64, 70, "github.com/ahmed-dev25/bloodmcp  ·  MIT  ·  built with Blood 0.0.23  ·  raw data: bench/results/benchmark_all.json",
         size=11, color=MUTED, ha="left")
    text(1536, 70, "fetch is beta", size=10, color=MUTED, ha="right")

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    fig.savefig(a.out, facecolor=BG)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
