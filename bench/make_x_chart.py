#!/usr/bin/env python3
"""Renders the X/Twitter comparison chart from bench/results/benchmark_all.json.

Usage: python3 bench/make_x_chart.py [--results bench/results/benchmark_all.json] [--out bench/results/bloodmcp_x_comparison.png]
"""
import argparse, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BG = "#0b0f17"
PANEL = "#111827"
GRID = "#1f2937"
TEXT = "#e5e7eb"
MUTED = "#94a3b8"
BLOOD = "#f43f5e"
OFFICIAL = "#64748b"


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

    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": TEXT, "axes.labelcolor": TEXT,
                         "xtick.color": MUTED, "ytick.color": TEXT})
    fig = plt.figure(figsize=(16, 9), dpi=100, facecolor=BG)
    gs = fig.add_gridspec(3, 2, height_ratios=[0.9, 4.2, 1.25], hspace=0.35, wspace=0.18,
                          left=0.135, right=0.965, top=0.93, bottom=0.07)

    # Title
    fig.text(0.055, 0.955, "bloodmcp vs official MCP servers", fontsize=34, fontweight="bold", color=TEXT)
    fig.text(0.965, 0.955, "■ bloodmcp", fontsize=14, color=BLOOD, ha="right", fontweight="bold")
    fig.text(0.845, 0.955, "■ official (Node / Python)", fontsize=14, color=OFFICIAL, ha="right")
    fig.text(0.055, 0.915, "6 servers in one tiny native binary  ·  cold start + peak RSS  ·  4 vCPU / 8 GiB Linux  ·  median of 10 runs  ·  0 errors",
             fontsize=13, color=MUTED)

    # Left panel: peak RSS
    ax1 = fig.add_subplot(gs[1, 0])
    ax1.set_facecolor(PANEL)
    y = list(range(len(names)))
    h = 0.36
    ax1.barh([i + h / 2 for i in y], off_rss, height=h, color=OFFICIAL, label="official (Node / Python)")
    ax1.barh([i - h / 2 for i in y], blood_rss, height=h, color=BLOOD, label="bloodmcp")
    for i, (b, o) in enumerate(zip(blood_rss, off_rss)):
        ax1.text(b + 1.5, i - h / 2, f"{b:.1f} MiB", va="center", ha="left", fontsize=11, color=TEXT, fontweight="bold")
        ax1.text(o + 1.5, i + h / 2, f"{o:.1f} MiB  ({o / b:.0f}× more)", va="center", ha="left", fontsize=10, color=MUTED)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=11)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 135)
    ax1.set_xlabel("peak RSS (MiB)", fontsize=11, color=MUTED)
    ax1.set_title("Memory: peak RSS per server", fontsize=16, fontweight="bold", loc="left", pad=12, color=TEXT)
    ax1.grid(axis="x", color=GRID, linewidth=0.8)
    ax1.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax1.spines[s].set_visible(False)
    ax1.spines["bottom"].set_color(GRID)
    ax1.tick_params(axis="y", length=0)

    # Right panel: cold start (log scale)
    ax2 = fig.add_subplot(gs[1, 1])
    ax2.set_facecolor(PANEL)
    ax2.barh([i + h / 2 for i in y], off_ms, height=h, color=OFFICIAL, label="official (Node / Python)")
    ax2.barh([i - h / 2 for i in y], blood_ms, height=h, color=BLOOD, label="bloodmcp")
    for i, (b, o) in enumerate(zip(blood_ms, off_ms)):
        ax2.text(o * 1.12, i + h / 2, f"{o:.0f} ms", va="center", ha="left", fontsize=10, color=MUTED)
        ax2.text(b * 1.25, i - h / 2, f"{b:.1f} ms  ({o / b:.0f}× faster)", va="center", ha="left", fontsize=11, color=TEXT, fontweight="bold")
    ax2.set_xscale("log")
    ax2.set_xlim(0.4, 6000)
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.invert_yaxis()
    ax2.set_xlabel("cold start to initialize (ms, log scale)", fontsize=11, color=MUTED)
    ax2.set_title("Speed: cold start", fontsize=16, fontweight="bold", loc="left", pad=12, color=TEXT)
    ax2.grid(axis="x", color=GRID, linewidth=0.8)
    ax2.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax2.spines[s].set_visible(False)
    ax2.spines["bottom"].set_color(GRID)
    ax2.tick_params(axis="y", length=0)

    # Bottom stat cards
    cards = [
        ("95% less RAM", f"6 servers, 1 session: {st['bloodmcp_mib']['1']:.1f} MiB vs {st['official_mib']['1']:.1f} MiB"),
        ("5 sessions", f"{st['bloodmcp_mib']['5']:.0f} MiB vs {st['official_mib']['5'] / 1024:.1f} GiB  (saves ~{st['official_mib']['5'] / 1024 - st['bloodmcp_mib']['5'] / 1024:.1f} GiB)"),
        ("Up to 654× faster", "0.7 ms vs 458 ms cold start (time server)"),
    ]
    for i, (big, small) in enumerate(cards):
        ax = fig.add_subplot(gs[2, i] if i < 2 else gs[2, 1])
        if i == 2:
            ax.set_position([0.055 + 0.615, 0.075, 0.30, 0.115])
        elif i == 1:
            ax.set_position([0.055 + 0.31, 0.075, 0.29, 0.115])
        else:
            ax.set_position([0.055, 0.075, 0.29, 0.115])
        ax.set_facecolor(PANEL)
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(GRID)
        ax.text(0.04, 0.66, big, fontsize=20, fontweight="bold", color=BLOOD, transform=ax.transAxes)
        ax.text(0.04, 0.24, small, fontsize=11, color=TEXT, transform=ax.transAxes)

    fig.text(0.055, 0.025, "github.com/ahmed-dev25/bloodmcp  ·  MIT  ·  built with Blood 0.0.23  ·  raw data: bench/results/benchmark_all.json",
             fontsize=11, color=MUTED)
    fig.text(0.965, 0.025, "fetch is beta", fontsize=10, color=MUTED, ha="right")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    fig.savefig(a.out, facecolor=BG)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
