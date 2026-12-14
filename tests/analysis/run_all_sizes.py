#!/usr/bin/env python3
"""Runs run_size.py for every size and workload in the settings below, several at a time, and logs everything to files.

Every (size, workload) pair runs as its own job, with its own result files, so jobs never write to the same file.
Pairs that already have all their averages saved are skipped. After an interruption (a power cut, a crash, a reboot),
just start this script again. An unfinished pair continues from its last saved run.

Start it in the background, from anywhere:
    nohup python3 tests/analysis/run_all_sizes.py > /dev/null 2>&1 &
See what is done, what is running and what is missing, at any time:
    python3 tests/analysis/run_all_sizes.py --status
Follow the main log, or the output of one job:
    tail -f tests/analysis/results/by_size_1.5n/run_all_sizes.log
    tail -f tests/analysis/results/by_size_1.5n/logs/random_n1073741823.log

The main log ends with "ALL DONE" when everything finished, "FINISHED WITH ... FAILED" when some pairs failed,
or "STOPPED" when the script was killed. If it ends with none of these and --status says nothing is running,
the machine went down in the middle. In every case, start the script again to continue.
"""

import csv
import fcntl
import math
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ANALYSIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ANALYSIS_DIR))
from compare_trees import REPO_ROOT, TREES, build_benchmarks  # noqa: E402

# ----------------------------------------------------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------------------------------------------------
# The code supports at most 2^30 - 1 keys (see RESOURCE_ESTIMATES.md).
# This study searches 1.5n keys (ceil(1.5 * n)), so every key is searched at least once and m > n at every size. The
# benchmark reads the number of searches as an int, which allows 1.5n up to n = 2^30 - 1. For the 25n setup of
# Al-Adhami and Chheda, use QUERIES_PER_KEY = 25 and sizes up to 2^26 - 1; for a fixed number of searches, set
# QUERIES_PER_KEY = None. Each study needs its own OUTPUT_DIR.
SIZES = [
    1023, 4095, 16383, 65535, 262143, 1048575, 4194303, 16777215,  # 2^10 - 1 to 2^24 - 1
    33554431, 67108863, 134217727, 268435455,                      # 2^25 - 1 to 2^28 - 1
    536870911, 1073741823,                                         # 2^29 - 1 and 2^30 - 1
]
WORKLOADS = ["random", "sequential", "bitreversal", "zipf"]
AGAINST = ["rbt", "splay"]
# Searches per run: ceil(QUERIES_PER_KEY * n) when it is set (it may be a fraction, such as 1.5), otherwise QUERIES for every size.
QUERIES_PER_KEY = 1.5
QUERIES = 100_000
# Timed runs (TreeBenchmarkTime), to average the time.
RUNS = 5
# Counted runs (TreeBenchmarkAccess). The counts do not depend on the machine, only on the searches of each seed.
ACCESS_RUNS = 1
# Fewer timed runs for the largest sizes, where one run of one workload takes hours. Sizes not listed use RUNS.
RUNS_BY_SIZE = {
    16777215: 3,
    33554431: 3,
    67108863: 3,
    134217727: 2,
    268435455: 1,
    536870911: 1,
    1073741823: 1,
}

# How many jobs run at the same time. Each job uses one core. Parallel jobs share the memory and the caches, so their
# times are a little slower than alone, but the node access counts are exact either way. Keep it at or below the
# number of physical cores (16), so that no two jobs share a core.
JOBS = 12
# The most memory, in GB, that the running jobs may use together. Leave room for other users of the machine.
MEMORY_BUDGET_GB = 300
# Gives each job its own physical core, so the operating system does not move it around or pair it with another job.
PIN_TO_CORES = True

# Each study needs its own folder: a size cannot be resumed with a different number of searches.
OUTPUT_DIR = REPO_ROOT / "tests" / "analysis" / "results" / "by_size_1.5n"
BUILD_DIR = REPO_ROOT / "build"
# ----------------------------------------------------------------------------------------------------------------------

LOG_FILE = OUTPUT_DIR / "run_all_sizes.log"
JOB_LOG_DIR = OUTPUT_DIR / "logs"
LOCK_FILE = OUTPUT_DIR / "run_all_sizes.lock"
SELECTED_TREES = [tree for tree in TREES if tree == "tango" or tree in AGAINST]
POLL_SECONDS = 5


MAX_QUERIES = 2**31 - 1  # The benchmark reads the number of searches as an int.


def runs_for(n):
    return RUNS_BY_SIZE.get(n, RUNS)


def queries_for(n):
    return math.ceil(QUERIES_PER_KEY * n) if QUERIES_PER_KEY else QUERIES


def estimated_memory_bytes(n):
    """Peak memory of one benchmark process (RESOURCE_ESTIMATES.md), with 30% headroom. The splay tree is built from
    sorted keys, so it starts as a path, and its first search recurses n levels deep, using about 32 bytes of stack each."""
    return int(1.3 * (53 * n + 4 * queries_for(n) + (32 * n if "splay" in SELECTED_TREES else 0)))


def gigabytes(value):
    return f"{value / 1e9:,.1f} GB"


def duration(seconds):
    seconds = int(seconds)
    return f"{seconds // 3600}h {seconds % 3600 // 60:02d}m {seconds % 60:02d}s"


def log(message):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}", flush=True)


def is_done(n, workload):
    """A pair is done when its averages file covers every selected tree with enough timed and counted runs and the same queries."""
    try:
        with open(OUTPUT_DIR / "summaries" / f"{workload}_n{n}.csv", newline="") as file:
            rows = list(csv.DictReader(file))
        # Summaries saved before the time and the counts were separated counted every run.
        complete = {row["tree"] for row in rows if int(row["runs"]) >= runs_for(n) and int(row.get("access_runs", row["runs"])) >= ACCESS_RUNS
                    and int(row["queries"]) == queries_for(n)}
    except (OSError, KeyError, ValueError):
        return False
    return set(SELECTED_TREES) <= complete


def saved_runs(n, workload):
    """Counts the measurements already saved for a pair (a timed run and a counted run count one each), for the status report."""
    saved = set()
    try:
        with open(OUTPUT_DIR / "runs" / f"{workload}_n{n}.csv", newline="") as file:
            for row in csv.DictReader(file):
                try:
                    if row["tree"] not in SELECTED_TREES or int(row["queries"]) != queries_for(n):
                        continue
                    run = int(row["run"])
                    if run <= runs_for(n) and row.get("search_ms"):
                        saved.add((row["tree"], run, "time"))
                    if run <= ACCESS_RUNS and all(row.get(name) for name in ("accesses", "rotations", "splits", "joins", "tangos", "search_accesses")):
                        saved.add((row["tree"], run, "counts"))
                except (KeyError, TypeError, ValueError):
                    pass
    except OSError:
        pass
    return len(saved)


def available_memory_bytes():
    """The memory the system can still give out, from /proc/meminfo, or None if unknown."""
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except OSError:
        pass
    return None


def physical_cores():
    """Returns one logical CPU per physical core, among the CPUs this process may use."""
    chosen, seen = [], set()
    for cpu in sorted(os.sched_getaffinity(0)):
        try:
            siblings = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text().strip()
        except OSError:
            siblings = str(cpu)
        if siblings not in seen:
            seen.add(siblings)
            chosen.append(cpu)
    return chosen


def is_running():
    """Tells whether a copy of this script holds the lock, which the system frees as soon as that copy dies."""
    try:
        with open(LOCK_FILE, "a") as file:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(file, fcntl.LOCK_UN)
            return False
    except BlockingIOError:
        return True
    except OSError:
        return False


def print_status():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Runner: {'RUNNING' if is_running() else 'not running'}")
    print(f"Results: {OUTPUT_DIR}\n")
    print(f"{'n':>15}  {'searches':>15}  {'workload':<12} {'status':<9} {'saved':>12}  {'memory per job':>14}")
    totals = {"done": 0, "partial": 0, "missing": 0}
    for n in SIZES:
        for workload in WORKLOADS:
            expected = (runs_for(n) + ACCESS_RUNS) * len(SELECTED_TREES)
            saved = min(saved_runs(n, workload), expected)
            state = "done" if is_done(n, workload) else "partial" if saved else "missing"
            totals[state] += 1
            print(f"{n:>15,}  {queries_for(n):>15,}  {workload:<12} {state:<9} {saved:>5} / {expected:<4}  {gigabytes(estimated_memory_bytes(n)):>14}")
    print(f"\n{totals['done']} done, {totals['partial']} partial, {totals['missing']} missing.")
    print("A partial pair is one that was interrupted or is running now. It continues from its last saved run.")


class Runner:
    def __init__(self):
        self.running = {}  # (n, workload) -> dict with the process, its core, memory and start time.
        self.cores = []
        self.failed = []

    def start_job(self, n, workload):
        cpu = self.cores.pop(0) if self.cores else None
        JOB_LOG_DIR.mkdir(parents=True, exist_ok=True)
        job_log = open(JOB_LOG_DIR / f"{workload}_n{n}.log", "a")
        job_log.write(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} start{f' on cpu {cpu}' if cpu is not None else ''} =====\n")
        job_log.flush()
        command = [
            sys.executable, "-u", str(ANALYSIS_DIR / "run_size.py"),
            "--size", str(n), "--workloads", workload, "--against", *AGAINST,
            "--queries", str(queries_for(n)), "--runs", str(runs_for(n)), "--access-runs", str(ACCESS_RUNS),
            "--output-dir", str(OUTPUT_DIR), "--build-dir", str(BUILD_DIR), "--no-build",
        ]
        process = subprocess.Popen(
            command, stdout=job_log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
            preexec_fn=(lambda: os.sched_setaffinity(0, {cpu})) if cpu is not None else None,
        )
        job_log.close()
        self.running[(n, workload)] = {"process": process, "cpu": cpu, "memory": estimated_memory_bytes(n), "start": time.monotonic()}
        where = f" on cpu {cpu}" if cpu is not None else ""
        log(f"BEGIN n={n:,} {workload}{where} ({runs_for(n)} timed and {ACCESS_RUNS} counted runs, about {gigabytes(estimated_memory_bytes(n))})")

    def finish_jobs(self):
        for (n, workload), job in list(self.running.items()):
            code = job["process"].poll()
            if code is None:
                continue
            del self.running[(n, workload)]
            if job["cpu"] is not None:
                self.cores.append(job["cpu"])
            elapsed = duration(time.monotonic() - job["start"])
            if code == 0 and is_done(n, workload):
                log(f"DONE n={n:,} {workload} in {elapsed}")
            else:
                self.failed.append((n, workload))
                log(f"FAILED n={n:,} {workload} after {elapsed} (exit code {code}). See logs/{workload}_n{n}.log")

    def stop(self, signum, _frame):
        log(f"STOPPED by signal {signal.Signals(signum).name}. Stopping {len(self.running)} jobs; their saved runs are kept.")
        for job in self.running.values():
            job["process"].terminate()
        for job in self.running.values():
            job["process"].wait()
        sys.exit(130)

    def run(self):
        budget = MEMORY_BUDGET_GB * 1e9
        pending = [(n, workload) for n in sorted(SIZES, reverse=True) for workload in WORKLOADS]
        for n, workload in list(pending):
            if is_done(n, workload):
                log(f"SKIP n={n:,} {workload}: already done")
                pending.remove((n, workload))
            elif queries_for(n) > MAX_QUERIES:
                log(f"SKIP n={n:,} {workload}: {queries_for(n):,} searches do not fit in an int (at most {MAX_QUERIES:,})")
                self.failed.append((n, workload))
                pending.remove((n, workload))
            elif estimated_memory_bytes(n) > budget:
                log(f"SKIP n={n:,} {workload}: needs about {gigabytes(estimated_memory_bytes(n))}, more than MEMORY_BUDGET_GB")
                self.failed.append((n, workload))
                pending.remove((n, workload))

        if PIN_TO_CORES:
            self.cores = physical_cores()
            if len(self.cores) < JOBS:
                log(f"Only {len(self.cores)} physical cores for {JOBS} jobs, so the jobs are not pinned.")
                self.cores = []

        # The largest pairs start first, since they take the longest. Smaller ones fill the remaining cores and memory.
        waiting_for_memory = False
        while pending or self.running:
            self.finish_jobs()
            used = sum(job["memory"] for job in self.running.values())
            available = available_memory_bytes()
            for pair in list(pending):
                if len(self.running) >= JOBS:
                    break
                need = estimated_memory_bytes(pair[0])
                if used + need > budget or (available is not None and need > available):
                    continue
                pending.remove(pair)
                self.start_job(*pair)
                used += need
                if available is not None:
                    available -= need
            stuck = pending and not self.running
            if stuck and not waiting_for_memory:
                log(f"WAITING: the machine has only {gigabytes(available or 0)} free, not enough for the next job. Retrying until it frees up.")
            waiting_for_memory = bool(stuck)
            time.sleep(POLL_SECONDS)


def main():
    if "--status" in sys.argv[1:]:
        print_status()
        return
    if sys.argv[1:]:
        sys.exit(f"Usage: {sys.argv[0]} [--status]. The settings are at the top of the script.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    # Everything this script prints, including errors, goes to the main log.
    log_fd = os.open(LOG_FILE, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    os.dup2(log_fd, 1)
    os.dup2(log_fd, 2)

    lock = open(LOCK_FILE, "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("NOT STARTED: another copy is already running.")
        sys.exit(1)

    runner = Runner()
    # Closing the SSH session sends SIGHUP. Ignoring it keeps the study running after you log out, and the jobs
    # inherit this, so they keep running too. Use kill (SIGTERM) or Ctrl+C (SIGINT) to stop it on purpose.
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, runner.stop)

    log(f"========== START (pid {os.getpid()}, host {os.uname().nodename}) ==========")
    log(f"sizes: {', '.join(f'{n:,}' for n in SIZES)}")
    log(f"workloads: {' '.join(WORKLOADS)} | trees: {' '.join(SELECTED_TREES)} | queries: {f'{QUERIES_PER_KEY}n' if QUERIES_PER_KEY else f'{QUERIES:,}'} | timed runs: {RUNS}, by size: {RUNS_BY_SIZE} | counted runs: {ACCESS_RUNS}")
    log(f"jobs: {JOBS} | memory budget: {MEMORY_BUDGET_GB} GB | pinned: {PIN_TO_CORES}")
    # The splay tree recurses about n levels deep when a sequential scan starts over (more searches than keys).
    if "splay" in SELECTED_TREES and "sequential" in WORKLOADS and any(queries_for(n) > n for n in SIZES):
        import resource
        hard = resource.getrlimit(resource.RLIMIT_STACK)[1]
        need = 32 * max(n for n in SIZES if queries_for(n) > n)
        if hard != resource.RLIM_INFINITY and hard < need:
            log(f"WARNING: the stack hard limit is {gigabytes(hard)}, but the splay tree may need about {gigabytes(need)} on sequential scans. Those jobs may crash; ask for a higher limit (ulimit -Hs).")
        else:
            log(f"stack hard limit: {'unlimited' if hard == resource.RLIM_INFINITY else gigabytes(hard)} (enough for the splay tree)")
    build_benchmarks(BUILD_DIR)
    runner.run()

    if runner.failed:
        log(f"========== FINISHED WITH {len(runner.failed)} FAILED: {', '.join(f'n={n:,} {w}' for n, w in runner.failed)} ==========")
        log("Check their logs in logs/, then start this script again to retry them.")
        sys.exit(1)
    log("========== ALL DONE ==========")
    log(f"Join the results with: python3 {ANALYSIS_DIR / 'merge_results.py'} --input-dir {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
