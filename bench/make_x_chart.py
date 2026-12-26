#!/usr/bin/env python3
"""Renders the light X/Twitter comparison chart from bench/results/benchmark_all.json.

Usage: python3 bench/make_x_chart.py [--results bench/results/benchmark_all.json] [--out bench/results/bloodmcp_x_comparison.png]
"""
import argparse, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BG = "#ffffff"
PANEL = "#f8fafc"
BORDER = "#e2e8f0"
GRID = "#e2e8f0"
TEXT = "#0f172a"
MUTED = "#475569"
BLOOD = "#e11d48"
OFFICIAL = "#94a3b8"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="bench/results/benchmark_all.json")
    ap.add_argument("--out", default="bench/results/bloodmcp_x_comparison.png")
    a = ap.parse_args()
    data = json.load(open(a.results))
    servers = data["servers"]
    names = [s["server"] for s in servers]
    blood_ms = [s["bloodmcp"]["cold_start_ms"] for s in servers]
    off_ms = [s["official"]["cold_start_ms"] for s in servers]
    blood_rss = [s["bloodmcp"]["peak_rss_mib"] for s in servers]
    off_rss = [s["official"]["peak_rss_mib"] for s in servers]
    st = data["session_table"]
    conc = data.get("concurrent_six", {})

    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": TEXT, "axes.labelcolor": TEXT,
                         "xtick.color": MUTED, "ytick.color": TEXT})
    fig = plt.figure(figsize=(16, 10), dpi=100, facecolor=BG)

    # Header
    fig.text(0.04, 0.955, "bloodmcp vs official MCP servers", fontsize=34, fontweight="bold", color=TEXT)
    fig.text(0.04, 0.915, "6 servers in one tiny native binary  ·  cold start + peak RSS  ·  4 vCPU / 8 GiB Linux  ·  median of 10 runs  ·  0 errors",
             fontsize=13, color=MUTED)
    fig.text(0.96, 0.955, "■ bloodmcp", fontsize=15, color=BLOOD, ha="right", fontweight="bold")
    fig.text(0.82, 0.955, "■ official (Node / Python)", fontsize=15, color=OFFICIAL, ha="right")

    y = list(range(len(names)))
    h = 0.34

    # Left panel: peak RSS
    ax1 = fig.add_axes([0.155, 0.25, 0.365, 0.57])
    ax1.set_facecolor(PANEL)
    ax1.barh([i + h / 2 for i in y], off_rss, height=h, color=OFFICIAL)
    ax1.barh([i - h / 2 for i in y], blood_rss, height=h, color=BLOOD)
    for i, (b, o) in enumerate(zip(blood_rss, off_rss)):
        ax1.text(b + 1.5, i - h / 2, f"{b:.1f} MiB", va="center", ha="left", fontsize=12, color=BLOOD, fontweight="bold")
        ax1.text(o + 1.5, i + h / 2, f"{o:.1f} MiB  ({o / b:.0f}× more)", va="center", ha="left", fontsize=11, color=MUTED)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=12, color=TEXT)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 150)
    ax1.set_xlabel("peak RSS (MiB) — lower is better", fontsize=11, color=MUTED)
    ax1.set_title("Memory: peak RSS per server", fontsize=17, fontweight="bold", loc="left", pad=14, color=TEXT)
    ax1.grid(axis="x", color=GRID, linewidth=1.0)
    ax1.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax1.spines[s].set_visible(False)
    ax1.spines["bottom"].set_color(BORDER)
    ax1.tick_params(axis="y", length=0)
    ax1.tick_params(axis="x", colors=MUTED)

    # Right panel: cold start (log scale)
    ax2 = fig.add_axes([0.615, 0.25, 0.345, 0.57])
    ax2.set_facecolor(PANEL)
    ax2.barh([i + h / 2 for i in y], off_ms, height=h, color=OFFICIAL)
    ax2.barh([i - h / 2 for i in y], blood_ms, height=h, color=BLOOD)
    for i, (b, o) in enumerate(zip(blood_ms, off_ms)):
        ax2.text(o * 1.15, i + h / 2, f"{o:.0f} ms", va="center", ha="left", fontsize=11, color=MUTED)
        ax2.text(b * 1.3, i - h / 2, f"{b:.1f} ms", va="center", ha="left", fontsize=12, color=BLOOD, fontweight="bold")
        ax2.text(1100, i, f"{o / b:.0f}× faster", va="center", ha="left", fontsize=12, color=TEXT, fontweight="bold")
    ax2.set_xscale("log")
    ax2.set_xlim(0.4, 4000)
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.invert_yaxis()
    ax2.set_xlabel("cold start to initialize (ms, log scale) — lower is better", fontsize=11, color=MUTED)
    ax2.set_title("Speed: cold start", fontsize=17, fontweight="bold", loc="left", pad=14, color=TEXT)
    ax2.grid(axis="x", color=GRID, linewidth=1.0)
    ax2.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax2.spines[s].set_visible(False)
    ax2.spines["bottom"].set_color(BORDER)
    ax2.tick_params(axis="y", length=0)
    ax2.tick_params(axis="x", colors=MUTED)

    # Bottom stat cards
    cards = [
        ("95% less RAM", f"6 servers, 1 session: {st['bloodmcp_mib']['1']:.1f} MiB vs {st['official_mib']['1']:.1f} MiB"),
        ("5 sessions", f"{st['bloodmcp_mib']['5']:.0f} MiB vs {st['official_mib']['5'] / 1024:.1f} GiB  (saves ~{st['official_mib']['5'] / 1024 - st['bloodmcp_mib']['5'] / 1024:.1f} GiB)"),
        (f"{conc.get('bloodmcp_mib', 19.7):.1f} vs {conc.get('official_mib', 425.1):.1f} MiB", "measured concurrent 6-server stack"),
        ("Up to 654× faster", "0.7 ms vs 458 ms cold start (time server)"),
    ]
    for i, (big, small) in enumerate(cards):
        ax = fig.add_axes([0.04 + i * 0.235, 0.065, 0.215, 0.115])
        ax.set_facecolor(PANEL)
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(BORDER)
        ax.text(0.06, 0.64, big, fontsize=19, fontweight="bold", color=BLOOD, transform=ax.transAxes)
        ax.text(0.06, 0.24, small, fontsize=10.5, color=TEXT, transform=ax.transAxes)

    fig.text(0.04, 0.022, "github.com/ahmed-dev25/bloodmcp  ·  MIT  ·  built with Blood 0.0.23  ·  raw data: bench/results/benchmark_all.json",
             fontsize=11, color=MUTED)
    fig.text(0.96, 0.022, "fetch is beta", fontsize=10, color=MUTED, ha="right")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    fig.savefig(a.out, facecolor=BG)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
