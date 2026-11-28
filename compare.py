"""
compare.py - Performance comparison of the AI algorithms in SmartCart.

Experiment
    Random shopping lists of 5, 10 and 15 items, TRIALS lists per size
    (fixed random seed, so the results are repeatable).

Part 1 - Pathfinding (BFS vs DFS vs A*)
    The items are visited in list order, so only the pathfinder changes.
    Measures: route length (steps), cells explored on the route's legs,
    and time for all stop-to-stop searches.

Part 2 - Item order (List order vs Hill Climbing vs HC + Restarts)
    Distances come from A* (optimal), so only the ordering method changes.
    Measures: route length, time, % saved vs list order.

Output
    A table printed in the terminal,
    results/results.csv           every trial,
    results/summary.csv           averages,
    results/1_cells_explored.png, results/2_path_length.png,
    results/3_route_length.png
"""

import csv
import os
import random
import statistics
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from store import Store
from hill_climbing import (build_distance_table, route_cost, hill_climb,
                           hill_climb_restarts)

SIZES = [5, 10, 15]
TRIALS = 20
SEED = 2026
RESTARTS = 10
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")

# Colour per series (fixed order, colour-blind safe)
COLOURS = ["#257de0", "#f47230", "#00b894"]


def run():
    store = Store()
    rng = random.Random(SEED)
    rows = []

    for size in SIZES:
        for trial in range(TRIALS):
            products = rng.sample(store.products, size)
            stops = [store.entrance] + [p.pickup_cell for p in products] + [store.checkout]
            list_order = list(range(1, size + 1))
            seq = [0] + list_order + [size + 1]

            # ---- Part 1: pathfinding --------------------------------------
            tables = {}
            for algo in ["BFS", "DFS", "A*"]:
                dist, results, ms = build_distance_table(store, stops, algo)
                tables[algo] = dist
                legs = [results[a][b] for a, b in zip(seq, seq[1:])]
                rows.append({
                    "part": "pathfinding", "size": size, "trial": trial, "method": algo,
                    "route_length": route_cost(list_order, dist),
                    "cells_explored": sum(l.nodes_explored for l in legs),
                    "time_ms": round(ms, 3),
                })

            # ---- Part 2: item order (A* distances) ------------------------
            dist = tables["A*"]
            base = route_cost(list_order, dist)
            t0 = time.perf_counter()
            hc = hill_climb(list_order, dist)
            t_hc = (time.perf_counter() - t0) * 1000
            t0 = time.perf_counter()
            hcr = hill_climb_restarts(list_order, dist, RESTARTS, rng)
            t_hcr = (time.perf_counter() - t0) * 1000
            for method, cost, ms, evals in (("List order", base, 0.0, 0),
                                            ("Hill Climbing", hc.cost, t_hc, hc.evaluations),
                                            ("HC + Restarts", hcr.cost, t_hcr, hcr.evaluations)):
                rows.append({
                    "part": "order", "size": size, "trial": trial, "method": method,
                    "route_length": cost, "neighbours_checked": evals,
                    "saving_pct": round(100 * (base - cost) / base, 2),
                    "time_ms": round(ms, 3),
                })
    return rows


def summarise(rows):
    summary = []
    keys = sorted({(r["part"], r["size"], r["method"]) for r in rows},
                  key=lambda k: (k[0] != "pathfinding", k[1]))
    order = {"BFS": 0, "DFS": 1, "A*": 2, "List order": 0, "Hill Climbing": 1, "HC + Restarts": 2}
    keys.sort(key=lambda k: (k[0] != "pathfinding", k[1], order[k[2]]))
    for part, size, method in keys:
        group = [r for r in rows if (r["part"], r["size"], r["method"]) == (part, size, method)]
        s = {"part": part, "size": size, "method": method,
             "route_length": statistics.mean(r["route_length"] for r in group),
             "time_ms": statistics.mean(r["time_ms"] for r in group)}
        if part == "pathfinding":
            s["cells_explored"] = statistics.mean(r["cells_explored"] for r in group)
        else:
            s["saving_pct"] = statistics.mean(r["saving_pct"] for r in group)
            s["neighbours_checked"] = statistics.mean(r["neighbours_checked"] for r in group)
            s["best_count"] = sum(
                1 for r in group
                if r["route_length"] == min(x["route_length"] for x in rows
                                            if x["part"] == "order" and x["size"] == size
                                            and x["trial"] == r["trial"]))
        summary.append(s)
    return summary


def print_tables(summary):
    print(f"\nSmartCart comparison - {TRIALS} random lists per size, seed {SEED}\n")
    print("PART 1 - Pathfinding (items visited in list order)")
    print(f"{'Items':>5}  {'Algorithm':<10}{'Route length':>14}{'Cells explored':>16}{'Time (ms)':>12}")
    print("-" * 59)
    for s in summary:
        if s["part"] == "pathfinding":
            print(f"{s['size']:>5}  {s['method']:<10}{s['route_length']:>14.1f}"
                  f"{s['cells_explored']:>16.1f}{s['time_ms']:>12.2f}")
    print("\nPART 2 - Item order (A* distances)")
    print(f"{'Items':>5}  {'Method':<15}{'Route length':>14}{'Saved vs list':>15}"
          f"{'Neighbours':>12}{'Time (ms)':>11}{'Best of 3':>12}")
    print("-" * 86)
    for s in summary:
        if s["part"] == "order":
            print(f"{s['size']:>5}  {s['method']:<15}{s['route_length']:>14.1f}"
                  f"{s['saving_pct']:>14.1f}%{s['neighbours_checked']:>12.0f}"
                  f"{s['time_ms']:>11.2f}{s['best_count']:>8}/{TRIALS}")
    print()


def save_csv(rows, summary):
    os.makedirs(OUT, exist_ok=True)
    fields = ["part", "size", "trial", "method", "route_length", "cells_explored",
              "neighbours_checked", "saving_pct", "time_ms"]
    with open(os.path.join(OUT, "results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    fields = ["part", "size", "method", "route_length", "cells_explored",
              "neighbours_checked", "saving_pct", "best_count", "time_ms"]
    with open(os.path.join(OUT, "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for s in summary:
            w.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.items()})


def grouped_bar(summary, part, methods, metric, title, ylabel, filename, fmt="{:.0f}"):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=160)
    width = 0.26
    xs = range(len(SIZES))
    for i, method in enumerate(methods):
        vals = [next(s[metric] for s in summary
                     if s["part"] == part and s["size"] == size and s["method"] == method)
                for size in SIZES]
        pos = [x + (i - 1) * (width + 0.02) for x in xs]
        bars = ax.bar(pos, vals, width, color=COLOURS[i], label=method, zorder=3)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(v),
                    ha="center", va="bottom", fontsize=8, color="#3a3a3a")
    ax.set_xticks(list(xs))
    ax.set_xticklabels([f"{s} items" for s in SIZES])
    ax.set_ylabel(ylabel, color="#3a3a3a")
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color="#1f1f1f", pad=12)
    ax.grid(axis="y", color="#e7e7e7", linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
    ax.tick_params(colors="#3a3a3a", length=0)
    ax.legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, 1.0))
    ymax = ax.get_ylim()[1]
    ax.set_ylim(0, ymax * 1.15)
    fig.text(0.01, 0.01, f"Average over {TRIALS} random shopping lists per size",
             fontsize=8, color="#7a7a7a")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(OUT, filename))
    plt.close(fig)


def make_graphs(summary):
    grouped_bar(summary, "pathfinding", ["BFS", "DFS", "A*"], "cells_explored",
                "Cells explored: BFS vs DFS vs A*",
                "Cells explored (all legs of route)", "1_cells_explored.png")
    grouped_bar(summary, "pathfinding", ["BFS", "DFS", "A*"], "route_length",
                "Path length: BFS vs DFS vs A*",
                "Route length (steps, list order)", "2_path_length.png")
    grouped_bar(summary, "order", ["List order", "Hill Climbing", "HC + Restarts"],
                "route_length", "Route length: List order vs Hill Climbing vs HC + Restarts",
                "Route length (steps, A* distances)", "3_route_length.png")


if __name__ == "__main__":
    rows = run()
    summary = summarise(rows)
    print_tables(summary)
    save_csv(rows, summary)
    make_graphs(summary)
    print(f"Saved CSV files and 3 graphs to {OUT}/")
