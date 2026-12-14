#!/usr/bin/env python3
"""Joins the averages saved by run_size.py for each number of keys, and draws the charts and a Markdown table.

It reads every file in <input-dir>/summaries, so the sizes can come from separate runs, days or machines
(copy their summaries/ folders together). Sizes that are missing for a tree show as "-" in the table.

Files written inside --output-dir (by default the same as --input-dir):
    summary.csv                     the averages of every size, in one file
    results.md                      one table per workload, with the charts below it
    <workload>_time.png             search time per number of keys (<workload>_time_per_search.png when the searches change with n)
    <workload>_accesses.png         node accesses per search per number of keys

Examples, from the repository root:
    python3 tests/analysis/merge_results.py
    python3 tests/analysis/merge_results.py --input-dir tests/analysis/results/by_size --workloads random zipf
"""

import argparse
import csv
import math
import sys
from pathlib import Path

from compare_trees import COUNTERS, METRICS, TREES, WORKLOADS, draw_chart, positive_int, write_csv
from run_size import DEFAULT_OUTPUT_DIR

INTEGER_COLUMNS = {"n", "queries", "runs", "access_runs"}
TEXT_COLUMNS = {"tree", "workload"}


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Joins the per-size results of run_size.py into charts and a Markdown table.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="the --output-dir given to run_size.py")
    parser.add_argument("--output-dir", type=Path, help="where to save the charts and tables (default: --input-dir)")
    parser.add_argument("--workloads", nargs="+", choices=list(WORKLOADS), help="workloads to include (default: all found)")
    parser.add_argument("--trees", nargs="+", choices=list(TREES), help="trees to include (default: all found)")
    parser.add_argument("--sizes", nargs="+", type=positive_int, metavar="N", help="numbers of keys to include (default: all found)")
    return parser.parse_args()


def load_summaries(directory):
    paths = sorted(directory.glob("*.csv"))
    if not paths:
        sys.exit(f"No results found in {directory}. Run run_size.py first.")

    rows = {}
    for path in paths:
        with open(path, newline="") as file:
            for raw in csv.DictReader(file):
                # An empty value is a counter that the runs of that file did not record.
                row = {key: value if key in TEXT_COLUMNS else None if value == "" else int(value) if key in INTEGER_COLUMNS else float(value) for key, value in raw.items()}
                # Summaries saved before the time and the counts were separated counted every run.
                row.setdefault("access_runs", row["runs"])
                for name in COUNTERS[1:]:
                    row.setdefault(f"avg_{name}_per_search", None)
                key = (row["tree"], row["workload"], row["n"])
                if key in rows:
                    sys.exit(f"{path} repeats the results of {key}, already read from another file.")
                rows[key] = row
    return list(rows.values())


def describe_queries(summary, workload):
    """Returns the number of searches of a workload, or None if it changes with n, and a description of it."""
    rows = [row for row in summary if row["workload"] == workload]
    queries = {row["queries"] for row in rows}
    if len(queries) == 1:
        single = queries.pop()
        return single, f"{single:,} searches"
    # The scripts run ceil(K * n) searches, so K is recovered from any size and checked against all of them.
    per_key = round(rows[0]["queries"] / rows[0]["n"], 3)
    if all(math.ceil(per_key * row["n"]) == row["queries"] for row in rows):
        return None, f"m = {per_key:g}n searches"
    return None, "a number of searches that depends on n"


def format_cell(row, average, stdev, decimals):
    if row is None or row[average] is None:
        return "-"
    return f"{row[average]:,.{decimals}f} ± {row[stdev]:,.{decimals}f}"


def describe_runs(counts, kind):
    """Describes how many runs of one kind (timed or counted) the sizes were averaged over."""
    counts = sorted(set(counts) - {0})
    if not counts:
        return None
    text = f"{counts[0]} {kind} {'run' if counts[0] == 1 else 'runs'}" if len(counts) == 1 else f"{counts[0]} to {counts[-1]} {kind} runs"
    return text + (", depending on the size" if len(counts) > 1 else "")


def markdown_section(summary, workload, trees, queries, queries_text, runs_text, access_runs_text, charts):
    lookup = {(row["tree"], row["n"]): row for row in summary if row["workload"] == workload}
    sizes = sorted({n for _, n in lookup})

    lines = [f"## {WORKLOADS[workload]}", "", f"{queries_text.capitalize()} per run. The time is the average ± standard deviation over {runs_text or 'no runs'} (TreeBenchmarkTime); "
             f"the counts are the average ± standard deviation over {access_runs_text or 'no runs'} (TreeBenchmarkAccess). One run has a standard deviation of 0.", ""]
    # When the number of searches changes with n, the total times cannot be compared, so the time is given per search.
    time_table = ("time", f"Time for {queries:,} searches (ms)", 2) if queries else ("time_per_search", "Time per search (µs)", 3)
    for metric, title, decimals in (time_table, ("accesses", "Node accesses per search", 2)):
        average, stdev = METRICS[metric]["avg"], METRICS[metric]["stdev"]
        lines.append(f"### {title}")
        lines.append("")
        lines.append("| n | " + " | ".join(TREES[tree]["label"] for tree in trees) + " |")
        lines.append("|--:|" + "--:|" * len(trees))
        for n in sizes:
            lines.append(f"| {n:,} | " + " | ".join(format_cell(lookup.get((tree, n)), average, stdev, decimals) for tree in trees) + " |")
        lines.append("")
    # Restructuring work per search. Splits, joins and tangos are only made by the Tango tree.
    columns = [(tree, "rotations", f"{TREES[tree]['label']} rotations") for tree in trees]
    if "tango" in trees:
        columns += [("tango", name, f"Tango {name}") for name in ("splits", "joins", "tangos")]
    lines += ["### Operations per search", "", "| n | " + " | ".join(title for _, _, title in columns) + " |", "|--:|" + "--:|" * len(columns)]
    for n in sizes:
        cells = []
        for tree, name, _ in columns:
            row = lookup.get((tree, n))
            value = row.get(f"avg_{name}_per_search") if row else None
            cells.append("-" if value is None else f"{value:,.2f}")
        lines.append(f"| {n:,} | " + " | ".join(cells) + " |")
    lines.append("")
    for chart in charts:
        lines.append(f"![{chart.stem}]({chart.name})")
    lines.append("")
    return lines


def main():
    args = parse_arguments()
    args.output_dir = (args.output_dir or args.input_dir).resolve()
    summary = load_summaries(args.input_dir.resolve() / "summaries")
    if args.workloads:
        summary = [row for row in summary if row["workload"] in args.workloads]
    if args.trees:
        summary = [row for row in summary if row["tree"] in args.trees]
    if args.sizes:
        summary = [row for row in summary if row["n"] in args.sizes]
    if not summary:
        sys.exit("No results match the chosen workloads, trees and sizes.")
    for row in summary:
        row["stdev_us_per_search"] = None if row["stdev_search_ms"] is None else row["stdev_search_ms"] * 1000 / row["queries"]
    # Keeps the usual order of workloads, trees and sizes.
    summary.sort(key=lambda row: (list(WORKLOADS).index(row["workload"]), list(TREES).index(row["tree"]), row["n"]))

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import ticker
    except ImportError:
        plt = None
        print("Charts skipped: matplotlib is not installed. Install it with 'sudo apt install python3-matplotlib', or with 'pip install matplotlib' inside a virtual environment, then run this script again.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    workloads = [workload for workload in WORKLOADS if any(row["workload"] == workload for row in summary)]
    markdown = ["# Tango tree comparison", ""]
    written = ["summary.csv", "results.md"]
    for workload in workloads:
        rows = [row for row in summary if row["workload"] == workload]
        queries, queries_text = describe_queries(summary, workload)
        trees = [tree for tree in TREES if any(row["tree"] == tree for row in rows)]
        runs_text = describe_runs([row["runs"] for row in rows], "timed")
        access_runs_text = describe_runs([row["access_runs"] for row in rows], "counted")

        charts = []
        if plt is not None:
            # draw_chart reads these settings from the command line arguments of compare_trees.py.
            def chart_text(text):
                return text and (text if queries else f"{text} of {queries_text}")
            chart_args = argparse.Namespace(runs=max(row["runs"] for row in rows), runs_text=chart_text(runs_text),
                                            access_runs=max(row["access_runs"] for row in rows), access_runs_text=chart_text(access_runs_text),
                                            queries=queries, sizes=sorted({row["n"] for row in rows}), output_dir=args.output_dir)
            metrics = (["time" if queries else "time_per_search"] if runs_text else []) + (["accesses"] if access_runs_text else [])
            charts = [draw_chart(plt, ticker, rows, trees, workload, metric, chart_args) for metric in metrics]
            written += [chart.name for chart in charts]
        markdown += markdown_section(summary, workload, trees, queries, queries_text, runs_text, access_runs_text, charts)

    write_csv(args.output_dir / "summary.csv", summary)
    (args.output_dir / "results.md").write_text("\n".join(markdown))

    print(f"Joined {len({row['n'] for row in summary})} sizes. Results saved in {args.output_dir}:")
    for name in written:
        print(f"  {name}")


if __name__ == "__main__":
    main()
