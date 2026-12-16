#!/usr/bin/env python3
"""Compares the speed of the tango tree against other binary search trees.

For each workload and number of keys, every selected tree runs the same searches. Time and operation counts are
measured by two separate builds of the benchmark (see CMakeLists.txt):
  - TreeBenchmarkTime (models/time/, no analysis code) runs --runs times, to average the time.
  - TreeBenchmarkAccess (models/access/, with counters) runs --access-runs times. The counts do not depend on the
    machine, only on the searches drawn by each seed, so one run is usually enough.
Run r uses seed r in both, so every tree gets the same searches. The script saves the raw and the averaged results as
CSV files, and draws two charts per workload.

Examples, from the repository root:
    python3 tests/analysis/compare_trees.py --against splay
    python3 tests/analysis/compare_trees.py --against rbt splay --runs 10
    python3 tests/analysis/compare_trees.py --against rbt --workloads random zipf --sizes 1023 65535 --queries 500000
    python3 tests/analysis/compare_trees.py --queries-per-key 1.5
    python3 tests/analysis/compare_trees.py --runs 0 --access-runs 1     # only the counts
    python3 tests/analysis/compare_trees.py --access-runs 0              # only the time

"""

import argparse
import csv
import itertools
import math
import statistics
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

# Each tree keeps its color and marker whichever trees are selected, so charts stay comparable.
TREES = {
    "tango": {"label": "Tango tree", "color": "#2a78d6", "marker": "o"},
    "rbt": {"label": "Red-black tree", "color": "#eb6834", "marker": "s"},
    "splay": {"label": "Splay tree", "color": "#1baf7a", "marker": "D"},
}
WORKLOADS = {
    "random": "Uniformly random searches",
    "sequential": "Sequential scans",
    "bitreversal": "Bit-reversal searches",
    "zipf": "Zipf-distributed searches",
}
DEFAULT_SIZES = [1023, 4095, 16383, 65535, 262143, 1048575, 4194303, 16777215 ]

# What each chart shows. "avg" and "stdev" are columns of the summary.
METRICS = {
    "time": {"avg": "avg_search_ms", "stdev": "stdev_search_ms", "title": "search time", "end_label": "{:,.1f} ms"},
    "accesses": {"avg": "avg_accesses_per_search", "stdev": "stdev_accesses_per_search", "title": "node accesses", "end_label": "{:,.1f} nodes"},
    # Used by merge_results.py when the number of searches changes with n, so the total times cannot share an axis.
    "time_per_search": {"avg": "avg_us_per_search", "stdev": "stdev_us_per_search", "title": "time per search", "end_label": "{:,.2f} µs"},
}

# A recursive splay can go as deep as the number of keys, which does not fit in the default stack. The benchmark
# inserts the keys in increasing order, which makes the splay tree a path, so the first search of every workload
# recurses about n levels deep, using about 32 bytes per level: about 2 GB at 2^26 - 1 keys and 34 GB at 2^30 - 1.
# Only the stack actually used takes memory.
STACK_LIMIT_BYTES = 64 << 30

SURFACE = "#fcfcfb"
TEXT_PRIMARY = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
GRIDLINE = "#e1e0d9"
AXIS_LINE = "#c3c2b7"


def positive_float(text):
    value = float(text)
    if not value > 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return value


def nonnegative_int(text):
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("must be at least 0")
    return value


def positive_int(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Compares the speed of the tango tree against other trees and charts the results.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--against", nargs="+", choices=["rbt", "splay"], default=["rbt", "splay"], help="trees to compare the tango tree against")
    parser.add_argument("--workloads", nargs="+", choices=list(WORKLOADS), default=list(WORKLOADS), help="search patterns to run")
    parser.add_argument("--sizes", nargs="+", type=positive_int, default=DEFAULT_SIZES, metavar="N", help="numbers of keys to test")
    searches = parser.add_mutually_exclusive_group()
    searches.add_argument("--queries", type=positive_int, default=100_000, help="searches per run, the same for every size")
    searches.add_argument("--queries-per-key", type=positive_float, metavar="K", help="searches per run as a multiple of the number of keys: ceil(K * n) for each size, instead of --queries")
    add_run_arguments(parser)
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "tests" / "analysis" / "results", help="where to save the CSV files and charts")
    parser.add_argument("--build-dir", type=Path, default=REPO_ROOT / "build", help="the CMake build directory")
    return check_run_arguments(parser, parser.parse_args())


def add_run_arguments(parser):
    parser.add_argument("--runs", type=nonnegative_int, default=10, help="timed runs of each input (TreeBenchmarkTime), to average the time; 0 skips the time")
    parser.add_argument("--access-runs", type=nonnegative_int, default=1, help="counted runs of each input (TreeBenchmarkAccess); 0 skips the counts")


def check_run_arguments(parser, args):
    if args.runs == 0 and args.access_runs == 0:
        parser.error("--runs and --access-runs cannot both be 0")
    return args


def run_cmake(command):
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"Command failed: {' '.join(command)}\n{result.stdout}{result.stderr}")


BENCHMARK_TARGETS = ("TreeBenchmarkTime", "TreeBenchmarkAccess")


def benchmark_paths(build_dir):
    """The paths of the two benchmark builds: the one that measures time and the one that counts operations."""
    directory = build_dir / "tests" / "analysis"
    return tuple(directory / target for target in BENCHMARK_TARGETS)


def build_benchmarks(build_dir):
    """Compiles both builds of the benchmark and returns their paths (time, access)."""
    print("Building the benchmark...", flush=True)
    # Configuring is needed so that a build directory created before the benchmark existed learns about it.
    run_cmake(["cmake", "-S", str(REPO_ROOT), "-B", str(build_dir)])
    for target in BENCHMARK_TARGETS:
        run_cmake(["cmake", "--build", str(build_dir), "--target", target])
    return benchmark_paths(build_dir)


def raise_stack_limit():
    """Raises the stack limit, which the benchmark processes started by this script inherit."""
    try:
        import resource
    except ImportError:
        return  # The module only exists on Unix-like systems.

    soft, hard = resource.getrlimit(resource.RLIMIT_STACK)
    target = STACK_LIMIT_BYTES if hard == resource.RLIM_INFINITY else min(hard, STACK_LIMIT_BYTES)
    if soft != resource.RLIM_INFINITY and soft < target:
        resource.setrlimit(resource.RLIMIT_STACK, (target, hard))


# The counters printed by TreeBenchmarkAccess after the number of keys found, in order.
# search_accesses: the accesses of the descent to the key alone, without the tango operations (equal to accesses in the other trees).
COUNTERS = ["accesses", "rotations", "splits", "joins", "tangos", "search_accesses"]


def queries_for(n, args):
    """Searches per run for n keys: ceil(K * n) with --queries-per-key K, otherwise --queries."""
    return math.ceil(args.queries_per_key * n) if args.queries_per_key else args.queries


def queries_text(args):
    return f"m = {args.queries_per_key:g}n searches" if args.queries_per_key else f"{args.queries:,} searches"


def run_benchmark(binary, tree, workload, n, queries, seed, fields):
    """Runs the benchmark once in its own process and returns its output after the number of keys found, checking it has `fields` values."""
    command = [str(binary), tree, workload, str(n), str(queries), str(seed)]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"Benchmark failed with exit code {result.returncode}: {' '.join(command)}\n{result.stderr}")
    values = result.stdout.split()
    if len(values) != fields + 1:
        sys.exit(f"Unexpected benchmark output (rebuild it?): {' '.join(command)} printed {result.stdout.strip()!r}")
    return values


def check_found(found, queries, tree, binary):
    if int(found) != queries:
        sys.exit(f"{tree} found only {found} of {queries} keys ({binary.name})")


def measure_time(binary, tree, workload, n, queries, seed):
    """Runs TreeBenchmarkTime once and returns (build_ms, search_ms)."""
    build_ms, search_ms, found = run_benchmark(binary, tree, workload, n, queries, seed, fields=2)
    check_found(found, queries, tree, binary)
    return float(build_ms), float(search_ms)


def measure_counts(binary, tree, workload, n, queries, seed):
    """Runs TreeBenchmarkAccess once and returns a dict with the value of each name in COUNTERS."""
    found, *counters = run_benchmark(binary, tree, workload, n, queries, seed, fields=len(COUNTERS))
    check_found(found, queries, tree, binary)
    return dict(zip(COUNTERS, map(int, counters)))


def measure_run(time_binary, access_binary, tree, workload, n, queries, run, time=True, access=True):
    """Measures one run, with seed = run: the time if `time`, the counters if `access`. A part not measured is None."""
    row = {"tree": tree, "workload": workload, "n": n, "queries": queries, "run": run, "build_ms": None, "search_ms": None, **dict.fromkeys(COUNTERS)}
    if time:
        row["build_ms"], row["search_ms"] = measure_time(time_binary, tree, workload, n, queries, seed=run)
    if access:
        row.update(measure_counts(access_binary, tree, workload, n, queries, seed=run))
    return row


def collect_measurements(time_binary, access_binary, trees, args):
    """Runs every input. The trees alternate within each run, so slow drifts in the machine affect them equally."""
    rows = []
    inputs = list(itertools.product(args.workloads, args.sizes))
    for step, (workload, n) in enumerate(inputs, start=1):
        print(f"[{step}/{len(inputs)}] {workload}, n={n:,}", flush=True)
        for run in range(1, max(args.runs, args.access_runs) + 1):
            for tree in trees:
                # The seed depends only on the run, so all the trees get the same searches.
                rows.append(measure_run(time_binary, access_binary, tree, workload, n, queries_for(n, args), run,
                                        time=run <= args.runs, access=run <= args.access_runs))
    return rows


def mean_and_stdev(values):
    """The average and the standard deviation (0 for a single value), or (None, None) when there is no value."""
    if not values:
        return None, None
    return statistics.mean(values), statistics.stdev(values) if len(values) > 1 else 0.0


def summarize(rows):
    """Averages the runs of each (tree, workload, n) input: the times over the timed runs, the counters over the counted runs."""
    groups = {}
    for row in rows:
        groups.setdefault((row["tree"], row["workload"], row["n"]), []).append(row)

    summary = []
    for (tree, workload, n), runs in groups.items():
        queries = runs[0]["queries"]
        timed = [run for run in runs if run["search_ms"] is not None]
        counted = [run for run in runs if run["accesses"] is not None]
        average, stdev = mean_and_stdev([run["search_ms"] for run in timed])
        accesses, accesses_stdev = mean_and_stdev([run["accesses"] / queries for run in counted])
        summary.append({
            "tree": tree,
            "workload": workload,
            "n": n,
            "queries": queries,
            "runs": len(timed),
            "access_runs": len(counted),
            "avg_search_ms": average,
            "stdev_search_ms": stdev,
            "avg_us_per_search": None if average is None else average * 1000 / queries,
            "stdev_us_per_search": None if stdev is None else stdev * 1000 / queries,
            "avg_build_ms": mean_and_stdev([run["build_ms"] for run in timed])[0],
            "avg_accesses_per_search": accesses,
            "stdev_accesses_per_search": accesses_stdev,
            # Runs saved before these counters existed have no value for them, so their average is left empty.
            **{f"avg_{name}_per_search": statistics.mean(run[name] / queries for run in counted) if counted and all(run.get(name) is not None for run in counted) else None
               for name in COUNTERS[1:]},
        })
    return summary


def write_csv(path, rows):
    with open(path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({key: f"{value:.3f}" if isinstance(value, float) else "" if value is None else value for key, value in row.items()})


def plural_runs(count):
    return f"{count} {'run' if count == 1 else 'runs'}"


def cell(value, width):
    return f"{'-':>{width}}" if value is None else f"{value:>{width},.2f}"


def print_summary(summary, trees, args):
    lookup = {(row["tree"], row["workload"], row["n"]): row for row in summary}
    for workload in args.workloads:
        print(f"\n{WORKLOADS[workload]}, {queries_text(args)}")
        if args.runs:
            print(f"Average ms over {plural_runs(args.runs)} (TreeBenchmarkTime):")
            print(f"{'n':>12}" + "".join(f"{TREES[tree]['label'] + ' ms':>20}" for tree in trees))
            for n in args.sizes:
                print(f"{n:>12,}" + "".join(cell(lookup[(tree, workload, n)]["avg_search_ms"], 20) for tree in trees))
        if args.access_runs:
            print(f"Per search, over {plural_runs(args.access_runs)} (TreeBenchmarkAccess):")
            print(f"{'n':>12}" + "".join(f"{TREES[tree]['label'] + ' nodes':>23}" for tree in trees) + "".join(f"{TREES[tree]['label'] + ' rotations':>27}" for tree in trees)
                  + f"{'Tango splits':>16}{'Tango joins':>16}{'Tangos':>12}")
            for n in args.sizes:
                rows = {tree: lookup[(tree, workload, n)] for tree in trees}
                tango = rows["tango"]
                print(f"{n:>12,}" + "".join(cell(rows[tree]["avg_accesses_per_search"], 23) for tree in trees) + "".join(cell(rows[tree]["avg_rotations_per_search"], 27) for tree in trees)
                      + cell(tango["avg_splits_per_search"], 16) + cell(tango["avg_joins_per_search"], 16) + cell(tango["avg_tangos_per_search"], 12))


def style_axes(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS_LINE)
        ax.spines[side].set_linewidth(0.75)
    ax.tick_params(which="both", color=AXIS_LINE, labelcolor=TEXT_SECONDARY, labelsize=9)
    ax.grid(axis="y", which="major", color=GRIDLINE, linewidth=0.75, linestyle="solid")
    ax.set_axisbelow(True)


def add_end_labels(fig, ax, ends, value_format):
    """Writes the name and time beside each line's last point, skipping labels that would overlap. The legend still identifies those lines."""
    fig.canvas.draw()
    heights = [ax.transData.transform((x, y))[1] for _, x, y in ends]
    minimum_gap = 15 * fig.dpi / 72
    for index, (label, x, y) in enumerate(ends):
        if all(abs(heights[index] - other) >= minimum_gap for position, other in enumerate(heights) if position != index):
            ax.annotate(f"{label}\n{value_format.format(y)}", (x, y), xytext=(9, 0), textcoords="offset points", va="center", fontsize=8.5, color=TEXT_PRIMARY)


def axis_label(metric, use_log_scale, queries):
    if metric == "time":
        return f"Time for {queries:,} searches (ms{', log scale' if use_log_scale else ''})"
    if metric == "time_per_search":
        return f"Time per search (µs{', log scale' if use_log_scale else ''})"
    return f"Node accesses per search{' (log scale)' if use_log_scale else ''}"


def draw_chart(plt, ticker, summary, trees, workload, metric, args):
    """Draws one measure of one workload, for each tree and number of keys."""
    average_column = METRICS[metric]["avg"]
    stdev_column = METRICS[metric]["stdev"]
    fig, ax = plt.subplots(figsize=(8.5, 5), dpi=150, layout="constrained")
    fig.get_layout_engine().set(w_pad=0.12, h_pad=0.14)
    fig.patch.set_facecolor(SURFACE)
    style_axes(ax)

    values = []
    tops = []
    ends = []
    for tree in trees:
        style = TREES[tree]
        points = sorted((row for row in summary if row["tree"] == tree and row["workload"] == workload and row.get(average_column) is not None), key=lambda row: row["n"])
        if not points:
            continue
        sizes = [row["n"] for row in points]
        averages = [row[average_column] for row in points]
        # The lower edge stays positive so that it can be drawn on a log scale.
        lower = [max(row[average_column] - row[stdev_column], row[average_column] * 0.1) for row in points]
        upper = [row[average_column] + row[stdev_column] for row in points]
        ax.fill_between(sizes, lower, upper, color=style["color"], alpha=0.16, linewidth=0)
        ax.plot(sizes, averages, color=style["color"], marker=style["marker"], label=style["label"], linewidth=1.6, markersize=7, markeredgecolor=SURFACE, markeredgewidth=1.2, solid_capstyle="round", solid_joinstyle="round")
        values += averages
        tops += upper
        ends.append((style["label"], sizes[-1], averages[-1]))

    ax.set_xscale("log", base=2)
    sizes = sorted(args.sizes)
    # Sizes of the form 2^k - 1 are labeled 2^k, which stays readable with many sizes. Other sizes are written out.
    powers_of_two_minus_one = all((n + 1) & n == 0 for n in sizes)
    if powers_of_two_minus_one:
        ax.set_xticks(sizes, [f"$2^{{{(n + 1).bit_length() - 1}}}$" for n in sizes])
    else:
        ax.set_xticks(sizes, [f"{n:,}" for n in sizes])
        if len(sizes) > 8:
            ax.tick_params(axis="x", labelrotation=35)
    ax.xaxis.set_minor_locator(ticker.NullLocator())
    # Leaves room on the right of the last points for their labels.
    if len(sizes) > 1:
        span = sizes[-1] / sizes[0]
        ax.set_xlim(sizes[0] / span ** 0.04, sizes[-1] * span ** 0.2)
    else:
        ax.set_xlim(sizes[0] / 2, sizes[0] * 2)

    # The trees can differ by orders of magnitude. A log scale keeps the fastest one readable.
    use_log_scale = max(values) / min(values) >= 10
    if use_log_scale:
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(ticker.LogLocator(base=10, subs=(1, 2, 5)))
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda value, _: f"{value:,.10g}"))
        ax.yaxis.set_minor_formatter(ticker.NullFormatter())
    else:
        ax.set_ylim(0, max(tops) * 1.12)

    ax.set_xlabel("Number of keys (n), where a tick labeled $2^k$ means n = $2^k - 1$" if powers_of_two_minus_one else "Number of keys (n)", color=TEXT_SECONDARY, fontsize=9.5)
    ax.set_ylabel(axis_label(metric, use_log_scale, args.queries), color=TEXT_SECONDARY, fontsize=9.5)
    ax.annotate(f"{WORKLOADS[workload]}: {METRICS[metric]['title']}", (0, 1), xycoords="axes fraction", xytext=(0, 48), textcoords="offset points", fontsize=13, fontweight="bold", color=TEXT_PRIMARY)
    # The time comes from the timed runs and the accesses from the counted runs. merge_results.py sets the *_text
    # settings when the sizes were averaged over different numbers of runs.
    if metric == "accesses":
        count, runs_text = args.access_runs, getattr(args, "access_runs_text", None)
    else:
        count, runs_text = args.runs, getattr(args, "runs_text", None)
    runs_text = runs_text or f"{count} runs"
    if getattr(args, "queries_per_key", None):
        runs_text += f" of {queries_text(args)}"
    note = f"Average of {runs_text}. The shaded area shows one standard deviation." if count > 1 else "A single run (seed 1), with no average."
    ax.annotate(note, (0, 1), xycoords="axes fraction", xytext=(0, 31), textcoords="offset points", fontsize=9, color=TEXT_SECONDARY)
    legend = ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=len(trees), frameon=False, fontsize=9, borderaxespad=0, handlelength=2.2, columnspacing=1.8, borderpad=0.2)
    for text in legend.get_texts():
        text.set_color(TEXT_PRIMARY)

    add_end_labels(fig, ax, ends, METRICS[metric]["end_label"])

    path = args.output_dir / f"{workload}_{metric}.png"
    fig.savefig(path, facecolor=SURFACE)
    plt.close(fig)
    return path


def draw_charts(summary, trees, args):
    """Draws the charts of every workload and returns their paths, or nothing if matplotlib is not installed."""
    try:
        import matplotlib
    except ImportError:
        print("\nCharts skipped: matplotlib is not installed. Install it with 'sudo apt install python3-matplotlib', or with 'pip install matplotlib' inside a virtual environment, then run this script again.")
        return []

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import ticker

    # With --queries-per-key the number of searches grows with n, so total times cannot share an axis: chart the time per search.
    metrics = (["time_per_search" if args.queries_per_key else "time"] if args.runs else []) + (["accesses"] if args.access_runs else [])
    return [draw_chart(plt, ticker, summary, trees, workload, metric, args) for workload in args.workloads for metric in metrics]


def main():
    args = parse_arguments()
    args.sizes = sorted(set(args.sizes))
    # Follows the order of TREES, so tables and charts always list the trees the same way.
    trees = [tree for tree in TREES if tree == "tango" or tree in args.against]

    time_binary, access_binary = build_benchmarks(args.build_dir.resolve())
    raise_stack_limit()
    rows = collect_measurements(time_binary, access_binary, trees, args)
    summary = summarize(rows)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "runs.csv", rows)
    write_csv(args.output_dir / "summary.csv", summary)
    print_summary(summary, trees, args)
    charts = draw_charts(summary, trees, args)

    print(f"\nResults saved in {args.output_dir}:")
    for name in ["runs.csv", "summary.csv"] + [chart.name for chart in charts]:
        print(f"  {name}")


if __name__ == "__main__":
    main()
