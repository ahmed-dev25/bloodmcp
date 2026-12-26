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
    text(64, 945, "bloodmcp vs official MCP servers", size=36, weight="bold", ha="left")
    text(64, 900, "6 servers in one tiny native binary  ·  4 vCPU / 8 GiB Linux  ·  median of 10 runs  ·  0 errors",
         size=14, color=MUTED, ha="left")
    text(1536, 900, "■ bloodmcp", size=16, color=BLOOD, weight="bold", ha="right")
    text(1280, 900, "■ official (Node / Python)", size=16, color=OFFICIAL, ha="right")

    # Table geometry: 5 columns
    x0, x1 = 64, 1536
    cols = [x0, 430, 710, 990, 1263, x1]
    gy, gh = 842, 48
    box(x0, gy, x1 - x0, gh, HEADER_BG, BORDER)
    text((cols[0] + cols[1]) / 2, gy + gh / 2, "Server", size=17, weight="bold", color=MUTED)
    text((cols[1] + cols[3]) / 2, gy + gh / 2, "Cold start (ms)", size=17, weight="bold", color=TEXT)
    text((cols[3] + cols[5]) / 2, gy + gh / 2, "Peak RSS (MiB)", size=17, weight="bold", color=TEXT)

    sy, sh = 794, 48
    box(x0, sy, x1 - x0, sh, BG, BORDER)
    for i, label in [(1, "bloodmcp"), (2, "official"), (3, "bloodmcp"), (4, "official")]:
        color = BLOOD if label == "bloodmcp" else OFFICIAL
        text((cols[i] + cols[i + 1]) / 2, sy + sh / 2, label, size=16, color=color, weight="bold")

    # Data rows
    row_h = 92
    y = sy
    for idx, s in enumerate(servers):
        y -= row_h
        if idx % 2 == 1:
            box(x0, y, x1 - x0, row_h, ROW_ALT)
        b, o = s["bloodmcp"], s["official"]
        name = s["server"]
        if name == "fetch":
            name = "fetch (beta)"
        text(cols[0] + 22, y + row_h / 2 + 12, name, size=20, weight="bold", ha="left")
        text(cols[0] + 22, y + row_h / 2 - 18, f"{o['cold_start_ms'] / b['cold_start_ms']:.0f}× faster  ·  {o['peak_rss_mib'] / b['peak_rss_mib']:.0f}× less RAM",
             size=12.5, color=MUTED, ha="left")
        text((cols[1] + cols[2]) / 2, y + row_h / 2, f"{b['cold_start_ms']:.1f} ms", size=26, color=BLOOD, weight="bold")
        text((cols[2] + cols[3]) / 2, y + row_h / 2, f"{o['cold_start_ms']:.0f} ms", size=24, color=OFFICIAL)
        text((cols[3] + cols[4]) / 2, y + row_h / 2, f"{b['peak_rss_mib']:.1f} MiB", size=26, color=BLOOD, weight="bold")
        text((cols[4] + cols[5]) / 2, y + row_h / 2, f"{o['peak_rss_mib']:.1f} MiB", size=24, color=OFFICIAL)
    table_bottom = y

    for x in cols[1:-1]:
        ax.plot([x, x], [table_bottom, gy + gh], color=BORDER, linewidth=1.0)
    for yy in (table_bottom, sy, gy, gy + gh):
        ax.plot([x0, x1], [yy, yy], color=BORDER, linewidth=1.0)

    # Summary cards
    cards = [
        ("95% less RAM", f"6 servers, 1 session: {st['bloodmcp_mib']['1']:.1f} MiB vs {st['official_mib']['1']:.1f} MiB"),
        ("5 sessions", f"{st['bloodmcp_mib']['5']:.0f} MiB vs {st['official_mib']['5'] / 1024:.1f} GiB  (saves ~{st['official_mib']['5'] / 1024 - st['bloodmcp_mib']['5'] / 1024:.1f} GiB)"),
        ("Up to 654× faster", "0.7 ms vs 458 ms cold start (time server)"),
    ]
    cw, ch, cy = 464, 112, 62
    for i, (big, small) in enumerate(cards):
        cx = 64 + i * (cw + 40)
        box(cx, cy, cw, ch, ROW_ALT, BORDER, radius=10)
        text(cx + 24, cy + ch - 38, big, size=24, color=BLOOD, weight="bold", ha="left")
        text(cx + 24, cy + 28, small, size=13, color=TEXT, ha="left")

    text(64, 26, "github.com/ahmed-dev25/bloodmcp  ·  MIT  ·  built with Blood 0.0.23  ·  raw data: bench/results/benchmark_all.json",
         size=11, color=MUTED, ha="left")
    text(1536, 26, "fetch is beta", size=10, color=MUTED, ha="right")

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    fig.savefig(a.out, facecolor=BG)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
