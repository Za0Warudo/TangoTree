#!/usr/bin/env python3
"""Runs the benchmark for one number of keys and saves the results, so a long study can be split into pieces.

Each run is saved to disk as soon as it finishes. If the script stops early (a crash, a power cut, a lost
connection), running the same command again skips the runs already saved and continues from there.
When every run of a workload is done, the script also saves its averages. Afterwards, merge_results.py
joins the averages of all the sizes into charts and a Markdown table.

Files written inside --output-dir:
    runs/<workload>_n<N>.csv        every run, added as it finishes
    summaries/<workload>_n<N>.csv   the averages, written once all the runs are done

The time and the counts are measured separately (see compare_trees.py): --runs timed runs and --access-runs counted
runs. A saved line may hold the time, the counts, or both; the lines of the same tree and run are merged when read.
Running again with a higher --runs or --access-runs measures only what is missing. Running again with other trees adds
those trees. The number of queries must stay the same for a given workload and size.

Examples, from the repository root:
    python3 tests/analysis/run_size.py --size 1048575
    python3 tests/analysis/run_size.py --size 16777215 --against rbt --workloads random zipf --runs 10
    python3 tests/analysis/run_size.py --size 1048575 --runs 0 --access-runs 1     # only the counts
    for n in 1023 4095 16383 65535; do python3 tests/analysis/run_size.py --size $n || break; done
"""

import argparse
import csv
import os
import sys
from pathlib import Path

from compare_trees import (COUNTERS, REPO_ROOT, TREES, WORKLOADS, add_run_arguments, benchmark_paths, build_benchmarks, check_run_arguments, measure_run,
                           positive_int, raise_stack_limit, summarize, write_csv)

DEFAULT_OUTPUT_DIR = REPO_ROOT / "tests" / "analysis" / "results" / "by_size"
# Files saved before the rotation, split, join and tango counters existed have only the old fields. They are still read,
# with no value for the new counters, and rewritten with the new header before a new run is added.
KEY_FIELDS = ["tree", "workload", "n", "queries", "run"]
TIME_FIELDS = ["build_ms", "search_ms"]
OLD_RUN_FIELDS = KEY_FIELDS + TIME_FIELDS + ["accesses"]
# Files saved before the search access counter existed. Their counts are measured again.
PREVIOUS_RUN_FIELDS = KEY_FIELDS + TIME_FIELDS + ["accesses", "rotations", "splits", "joins", "tangos"]
RUN_FIELDS = KEY_FIELDS + TIME_FIELDS + COUNTERS


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Runs the benchmark for one number of keys, saving each run as it finishes so that an interrupted study can be resumed.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--size", type=positive_int, required=True, metavar="N", help="number of keys to test")
    parser.add_argument("--against", nargs="+", choices=["rbt", "splay"], default=["rbt", "splay"], help="trees to compare the tango tree against")
    parser.add_argument("--workloads", nargs="+", choices=list(WORKLOADS), default=list(WORKLOADS), help="search patterns to run")
    parser.add_argument("--queries", type=positive_int, default=100_000, help="searches per run")
    add_run_arguments(parser)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="where to save the CSV files")
    parser.add_argument("--build-dir", type=Path, default=REPO_ROOT / "build", help="the CMake build directory")
    parser.add_argument("--no-build", action="store_true", help="use the benchmark already built in --build-dir, for example when several copies of this script run at once")
    return check_run_arguments(parser, parser.parse_args())


def parse_run(raw):
    """Converts one CSV row to typed values, with None for the parts it does not hold. Raises ValueError or TypeError if the row is damaged."""
    if None in raw or any(raw.get(field) in (None, "") for field in KEY_FIELDS):
        raise ValueError("incomplete row")
    def value(field, kind):
        return kind(raw[field]) if raw.get(field) not in (None, "") else None
    row = {
        "tree": raw["tree"],
        "workload": raw["workload"],
        "n": int(raw["n"]),
        "queries": int(raw["queries"]),
        "run": int(raw["run"]),
        **{field: value(field, float) for field in TIME_FIELDS},
        **{name: value(name, int) for name in COUNTERS},
    }
    if row["tree"] not in TREES or row["workload"] not in WORKLOADS:
        raise ValueError("unknown tree or workload")
    if (row["build_ms"] is None) != (row["search_ms"] is None) or (row["search_ms"] is None and row["accesses"] is None):
        raise ValueError("incomplete row")
    return row


def has_time(row):
    return row is not None and row["search_ms"] is not None


def has_counts(row):
    # Rows saved before the rotation, split, join and tango counters existed lack them, so they are counted again.
    return row is not None and all(row[name] is not None for name in COUNTERS)


def merge_into(row, update):
    """Copies the measured parts of `update` into `row`, the saved line of the same tree and run."""
    for field in TIME_FIELDS + COUNTERS:
        if update[field] is not None:
            row[field] = update[field]


def write_runs_atomically(path, rows):
    """Replaces the file in one step, so a failure during the write cannot leave it half written."""
    temporary = path.with_suffix(".tmp")
    with open(temporary, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=RUN_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: f"{value:.3f}" if isinstance(value, float) else "" if value is None else value for key, value in row.items()})
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary, path)


def load_saved_runs(path, workload, n, queries):
    """Reads the runs saved by earlier attempts. Drops any line damaged by an interruption and rewrites the file without it."""
    if not path.exists():
        return []

    text = path.read_text(errors="replace")
    # A line without its final newline was cut off while being written.
    lines = text.split("\n")[:-1]
    rows = []
    damaged = len(text.split("\n")[-1].strip("\0 \r")) > 0
    header = lines[0].strip() if lines else ""
    old_headers = (",".join(OLD_RUN_FIELDS), ",".join(PREVIOUS_RUN_FIELDS))
    if header in old_headers:
        damaged = True  # Rewrites the file with the new header, so new runs can be appended to it.
    if header == ",".join(RUN_FIELDS) or header in old_headers:
        by_run = {}
        for raw in csv.DictReader(lines):
            try:
                row = parse_run(raw)
            except (ValueError, TypeError):
                damaged = True
                continue
            if row["workload"] != workload or row["n"] != n:
                sys.exit(f"{path} holds results of another input ({row['workload']}, n={row['n']}). Move it away and run again.")
            if row["queries"] != queries:
                sys.exit(f"{path} holds runs with {row['queries']:,} queries, but this command asks for {queries:,}. "
                         f"Use --queries {row['queries']}, or a different --output-dir.")
            # The time and the counts of a run can be on separate lines, saved at different times.
            key = (row["tree"], row["run"])
            if key in by_run:
                merge_into(by_run[key], row)
            else:
                by_run[key] = row
                rows.append(row)
    else:
        damaged = damaged or bool(text.strip("\0 \r\n"))

    if damaged:
        print(f"  {path.name}: rewrote the file (damaged lines dropped, or old header updated), kept {len(rows)} runs", flush=True)
        write_runs_atomically(path, rows)
    return rows


def append_run(path, row):
    """Adds one run to the file and forces it to disk, so it survives a power cut."""
    is_new = not path.exists() or path.stat().st_size == 0
    with open(path, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=RUN_FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow({key: f"{value:.3f}" if isinstance(value, float) else "" if value is None else value for key, value in row.items()})
        file.flush()
        os.fsync(file.fileno())


def write_summary(path, rows, runs, access_runs):
    """Averages the time of runs 1 to `runs` and the counts of runs 1 to `access_runs`, for every tree that has all of them, and saves the averages."""
    complete = []
    for tree in TREES:
        used = []
        for row in sorted((row for row in rows if row["tree"] == tree), key=lambda row: row["run"]):
            # Only the parts asked for are averaged, even if more were saved earlier.
            time, counts = row["run"] <= runs and has_time(row), row["run"] <= access_runs and has_counts(row)
            if time or counts:
                used.append({**row, **({} if time else dict.fromkeys(TIME_FIELDS)), **({} if counts else dict.fromkeys(COUNTERS))})
        if sum(has_time(row) for row in used) == runs and sum(has_counts(row) for row in used) == access_runs:
            complete += used
    temporary = path.with_suffix(".tmp")
    write_csv(temporary, summarize(complete))
    os.replace(temporary, path)
    return sorted({row["tree"] for row in complete}, key=list(TREES).index)


def run_workload(time_binary, access_binary, trees, workload, args):
    n = args.size
    name = f"{workload}_n{n}.csv"
    runs_path = args.output_dir / "runs" / name
    summary_path = args.output_dir / "summaries" / name

    rows = load_saved_runs(runs_path, workload, n, args.queries)
    saved = {(row["tree"], row["run"]): row for row in rows}
    # What each (run, tree) still needs: the time, the counts, or both.
    pending = []
    for run in range(1, max(args.runs, args.access_runs) + 1):
        for tree in trees:
            row = saved.get((tree, run))
            time, access = run <= args.runs and not has_time(row), run <= args.access_runs and not has_counts(row)
            if time or access:
                pending.append((run, tree, time, access))
    total = (args.runs + args.access_runs) * len(trees)
    missing = sum(time + access for _, _, time, access in pending)
    print(f"{WORKLOADS[workload]}, n={n:,}: {total - missing} of {total} measurements already saved ({args.runs} timed and {args.access_runs} counted runs per tree)", flush=True)

    for run, tree, time, access in pending:
        print(f"  run {run}, {TREES[tree]['label']}: {' and '.join(part for part, wanted in (('time', time), ('counts', access)) if wanted)}", flush=True)
        # The seed depends only on the run, so all the trees get the same searches.
        row = measure_run(time_binary, access_binary, tree, workload, n, args.queries, run, time=time, access=access)
        append_run(runs_path, row)
        if (tree, run) in saved:
            merge_into(saved[(tree, run)], row)
        else:
            saved[(tree, run)] = row
            rows.append(row)

    summarized = write_summary(summary_path, rows, args.runs, args.access_runs)
    print(f"  averages saved in {summary_path} for: {', '.join(TREES[tree]['label'] for tree in summarized)}", flush=True)


def main():
    args = parse_arguments()
    args.output_dir = args.output_dir.resolve()
    # Follows the order of TREES, so the files always list the trees the same way.
    trees = [tree for tree in TREES if tree == "tango" or tree in args.against]

    build_dir = args.build_dir.resolve()
    if args.no_build:
        time_binary, access_binary = benchmark_paths(build_dir)
        for binary in (time_binary, access_binary):
            if not binary.exists():
                sys.exit(f"{binary} does not exist. Run once without --no-build to compile it.")
    else:
        time_binary, access_binary = build_benchmarks(build_dir)
    raise_stack_limit()

    (args.output_dir / "runs").mkdir(parents=True, exist_ok=True)
    (args.output_dir / "summaries").mkdir(parents=True, exist_ok=True)
    for workload in args.workloads:
        run_workload(time_binary, access_binary, trees, workload, args)
    print(f"\nDone. Join the sizes with: python3 tests/analysis/merge_results.py --input-dir {args.output_dir}")


if __name__ == "__main__":
    main()
