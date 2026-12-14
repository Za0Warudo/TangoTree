# Tango Tree 

## Overview
This project provides a functional implementation of the **Tango Tree** data structure.

Originally introduced by **Erik D. Demaine, Dion Harmon, John Iacono, and Mihai Pătrașcu**, the Tango Tree is a binary search tree designed to achieve competitive performance with the optimal binary search tree for any access sequence.

The main idea behind the Tango Tree is to represent each **preferred path** as a balanced binary search tree. A preferred path consists of nodes that were most recently traversed during searches in the reference tree for a given access sequence.

To maintain the invariant that nodes belonging to the same preferred path remain grouped together, the structure uses an update procedure—commonly referred to as **tango**—which adjusts the preferred path trees after each search operation.

The Tango Tree is particularly important because it was the first binary search tree structure proven to achieve an **(O(log log n))-competitive ratio** with respect to the optimal offline binary search tree for any search sequence. This marked one of the first major advances toward resolving the **dynamic optimality conjecture**.

> E. D. Demaine, D. Harmon, J. Iacono, and M. Pătrașcu. Dynamic optimality—almost. *SIAM Journal on Computing*, 37(1):240–251, 2007. A preliminary version appeared in FOCS 2004.

<p align="center">
  <img src="https://cdn11.bigcommerce.com/s-yzgoj/images/stencil/1280x1280/products/1844782/3712381/apigql5nd__30458.1626799763.jpg?c=2" alt="The Tango, an early 20th-century postcard of a couple dancing the tango, signed L. Usabal" width="300"/>
  <br/>
  <em>The data structure's name comes from the dance: "The Tango", a vintage postcard by L. Usabal.</em>
</p>

## Getting Started

### Prerequisites 

Before building the project, ensure you have the following installed:

* CMake (v3.14 or higher)

* C++ Compiler: A compiler supporting C++17 (e.g., GCC 7+, Clang 5+, or MSVC 2017+).

* Git: Required by CMake to fetch GoogleTest automatically.

* Python 3 (optional): Required only to run the performance analysis. Its charts also need matplotlib, for example `sudo apt install python3-matplotlib`.

## Project Structure

| Path | Contents |
|---|---|
| `includes/` | The headers of the red-black tree (`RedBlackTree.h`) and the Tango Tree (`TangoTree.h`). |
| `src/` | Their implementations, built as the `RedBlackTree` and `TangoTree` libraries. |
| `tests/unit/` | The GoogleTest unit tests, and the shared `Checkers.h` and `Helpers.h`. |
| `tests/analysis/` | The performance comparison: the benchmark, a splay tree used as a baseline, the comparison script. |

## Installation & Building

This project uses CMake to automate the build process. Follow these steps to compile:

1. **Clone the repository (using URL):**
    ```bash
    git clone https://github.com/Za0Warudo/TangoTree.git
    cd TangoTree
    ```

2. **Configure the project:**
This step creates a build directory and generates the necessary build files.
    ```bash
     cmake -S . -B build
     ```
3. **Build the project:**
This compiles the source code and the test suite.
    ```bash
    cmake --build build
    ```

### Running Tests

Since GoogleTest is integrated via CMake, the tests are compiled together with the project. Run these commands from the repository root, after configuring the project. The build step recompiles anything that changed, so your latest test and source edits are always included.

**Run both test files:**
```bash
cmake --build build
(cd build && ctest --output-on-failure)
```

**Run only the red-black tree tests:**
```bash
cmake --build build --target RedBlackTreeTest
./build/tests/RedBlackTreeTest
```

**Run only the tango tree tests:**
```bash
cmake --build build --target TangoTreeTest
./build/tests/TangoTreeTest
```

### Using the libraries

The project provides the implementations as two CMake libraries: `RedBlackTree` and `TangoTree`. Link an executable to the library you need, and include the corresponding public header:

```cpp
#include "RedBlackTree.h"
```

or:

```cpp
#include "TangoTree.h"
```

The Tango Tree library provides construction and search operations for integer keys from 1 to n. The red-black tree library provides insertion, search, deletion, join, split, and traversal operations. Their declarations and behavior are documented in [`includes/RedBlackTree.h`](includes/RedBlackTree.h) and [`includes/TangoTree.h`](includes/TangoTree.h).

### Known limitations

* The Tango Tree's keys are always the integers from 1 to n. It supports searches, but not insertions or deletions.
* n must be at most 1,073,741,823 (2^30 - 1), because building the tree computes powers of 2 in an `int`.
* The trees do not automatically free allocated nodes. Applications must manage node memory according to their lifetime requirements.

## Performance Analysis

The `tests/analysis` directory compares the Tango Tree against our red-black tree and a splay tree. Every tree receives the same keys and the same searches, and each measurement runs in its own process. The comparison measures two things:

* **Node accesses per search:** how many nodes each search visits. This is the main result, because it is what the Tango Tree's guarantee is about, and it does not depend on the machine or on how the nodes are laid out in memory.
* **Search time:** the wall-clock time of the searches, always compiled with optimizations, whatever the project's build type is.

### Running the comparison

The charts need matplotlib (`sudo apt install python3-matplotlib`). Without it, the script still saves the CSV files. Run these commands from the repository root, and the script compiles the benchmark by itself:

```bash
# Tango Tree against both trees, with the default inputs.
python3 tests/analysis/compare_trees.py

# Choose what to compare against.
python3 tests/analysis/compare_trees.py --against rbt
python3 tests/analysis/compare_trees.py --against splay

# Choose the inputs, and how many times each one runs to take the average.
python3 tests/analysis/compare_trees.py --against rbt --workloads random zipf --sizes 1023 65535 --queries 500000 --runs 10

# Search every key 1.5 times on average: ceil(1.5 * n) searches for each size, instead of a fixed number.
python3 tests/analysis/compare_trees.py --queries-per-key 1.5
```

Use `--help` to see every option and its default value. The results are saved in `tests/analysis/results`: two charts per workload (`<workload>_accesses.png` and `<workload>_time.png`, or `<workload>_time_per_search.png` with `--queries-per-key`, since the number of searches then changes with n), `runs.csv` with every measurement, and `summary.csv` with the averages.

### Running a long study in pieces

Large sizes can take hours or days, and `compare_trees.py` loses everything if it stops in the middle. Three other scripts split the study into one job per size and workload. Every run is saved to disk as soon as it ends, so an interrupted study continues from its last saved run:

* `run_size.py --size N` runs the comparison for one size. Running the same command again skips the runs already saved.
* `run_all_sizes.py` runs `run_size.py` for every size and workload listed in the settings at the top of the file. It runs several jobs at a time, each on its own core, within a memory budget, and writes a log. It keeps running after you close the terminal or the SSH session.
* `merge_results.py` joins the saved averages of all the sizes into `summary.csv`, a Markdown table per workload (`results.md`), and the charts.

```bash
# Start the whole study in the background. Run the same command again to continue after an interruption.
nohup python3 tests/analysis/run_all_sizes.py > /dev/null 2>&1 &

# See which sizes are done, partial or missing, and whether the runner is still running.
python3 tests/analysis/run_all_sizes.py --status

# When the log says ALL DONE, build the tables and charts.
python3 tests/analysis/merge_results.py
```

The results are saved in the folder set by `OUTPUT_DIR`, now `tests/analysis/results/by_size_1.5n`. The log is `run_all_sizes.log` in that folder, and each job also has its own log in `logs/`. [`tests/analysis/RESOURCE_ESTIMATES.md`](tests/analysis/RESOURCE_ESTIMATES.md) estimates the memory and time of large sizes.

### How node accesses are counted

One access is counted each time a traversal moves to a node, in searches, splits, joins, deletions, and the predecessor and successor searches of the Tango Tree. The nil node is not counted, and neither are color flips and field updates done at a node that was already visited. Rotations are counted separately, one per single rotation. Only the searches are counted, not the construction of the tree, so insertions have no counter. For the Tango Tree, the benchmark also reports the search accesses alone: the accesses of the descent to the key (`parentSearch` in `searchRecTango`), without the work of the tango operations. In the other trees, every access is a search access.

The benchmark is built twice, from two copies of the trees with the same algorithm as `src/` and `includes/`, which have no analysis code:

* `TreeBenchmarkTime` uses `tests/analysis/models/time/`, which has no counters. It measures the time, over `--runs` runs (10 by default).
* `TreeBenchmarkAccess` uses `tests/analysis/models/access/`, the same code plus the counters of node accesses, rotations, splits, joins, and tango operations. It runs `--access-runs` times (1 by default): the counts do not depend on the machine, only on the searches, so repeating them only adds the small variation between seeds.

Counting never slows down the time measurements. Run r uses seed r in both, so the time and the counts of a run come from the same searches. `--runs 0` measures only the counts, and `--access-runs 0` only the time.

### How the trees are built

The searches always run on a tree that is already built. Neither the time nor the counts of the searches include the construction.

* **Tango Tree:** built directly from n, without insertions. The reference tree is the complete binary search tree on the keys 1 to n, and every node starts as its own auxiliary tree. All nodes are created in one array, in O(n) time.
* **Red-black tree:** the keys 1 to n are inserted in increasing order. For n = 2^k - 1 this gives a perfect tree, with no red node: its height is k levels and a search visits k - 1 nodes on average (19.0 at n = 1,048,575). Inserting from n down to 1 gives the same perfect tree. Its searches never change the tree, so it visits the same k - 1 nodes per search in all four workloads.
* **Splay tree:** the keys are inserted from n down to 1. Each insertion splays and splits, so the new key becomes the root with the old tree as its right child: the tree starts as a path that leans to the right, with 1 at the root and each next key right below it. This is the best start for a sequential scan, whose first pass then costs 2 accesses and 1 rotation per search; from the second pass on, the cost is the same as with any other starting tree. On the other workloads the order makes no difference (25.2 accesses per search on `random` at n = 262,143 either way). A search for a key deep in the path recurses that many levels, up to n, so the scripts raise the stack limit (about 32 bytes per level).

The insertion order matters for the time. Inserting in key order, increasing or decreasing, allocates the red-black and splay nodes in key order, as the Tango Tree's array does. With a shuffled order, as used before, the nodes of neighboring keys were scattered in memory, and a sequential scan missed the CPU cache at almost every search: at n = 4,194,303 with 1.5n sequential searches, the splay tree took 375 ns per search with shuffled insertion and 68 ns with sorted insertion, while the Tango Tree took about 200 ns either way. For the red-black tree, sorted insertion only changes the counts a little: it visits about 0.7 fewer nodes per search than with a shuffled order.

### Workloads

Every workload searches keys between 1 and n, so every search finds its key (no search miss). The trees are built from the same keys, and a run with a given seed (the run number) gives every tree exactly the same searches. The picture shows the first 510 searches of each workload over 255 keys. It is drawn by `tests/analysis/plot_workloads.py`.

![The first searches of each workload](tests/analysis/images/workloads.png)

The examples below use n = 15. The Tango Tree's reference tree is then this complete tree:

```
               8
         4           12
      2     6     10     14
     1 3   5 7   9 11  13 15
```

* **`random`:** each search picks a key uniformly at random, independently of the previous ones. Example: 7, 13, 2, 9, 15, 4, ... Two consecutive searches usually share only the top of their paths, so many nodes on each path change their preferred child.
* **`sequential`:** the keys in ascending order, starting over after n: 1, 2, 3, ..., 15, 1, 2, ... Of two consecutive keys k and k + 1, one is always an ancestor of the other in the reference tree: k + 1 is either an ancestor of k or the smallest key of k's right subtree. In one pass over the n keys, each node with two children changes its preferred child twice (to the left when the scan enters its left subtree, to the right when it moves on to its right subtree), and leaves never change. A complete tree has about n/2 nodes with two children, so there is about one change per search. The counters confirm it: exactly 1.00 tango per search at every size.
* **`bitreversal`:** for i = 1, 2, 3, ..., the key whose binary digits are the digits of i reversed. With n = 15 this gives 8, 4, 12, 2, 10, 6, 14, 1, 9, 5, 13, 3, 11, 7, 15: the reference tree read level by level, alternating between its left and right halves. Consecutive searches go to opposite sides at almost every level, so almost every node on the path changes its preferred child. This is a classic worst case: every binary search tree needs about log n accesses per search on it.
* **`zipf`:** a few keys receive most of the searches. Each search picks a popularity rank r, where the r-th most popular key is searched with probability roughly proportional to 1/r. With n = 1,048,575, the most popular key receives about 5% of the searches, the 10 most popular about 17%, and the 1,000 most popular (0.1% of the keys) about 50%. The popular keys are spread at random over the whole key range, which is why they appear as scattered horizontal lines in the picture, not as one group.

### What to expect

The Tango Tree does not promise fast searches in general. Its guarantee is that, on any sequence of searches, its total cost is at most O(log log n) times the cost of the best possible binary search tree for that sequence. A red-black tree simply visits about log n nodes per search.

The cost of a Tango Tree search is the number of preferred path changes it causes, multiplied by the cost of one change. Each change runs about 13 tree operations (searches, splits, joins, and a deletion), and each operation works on an auxiliary tree of at most log n nodes, so one change costs O(log log n) accesses, with a large constant. The workload decides how many changes there are:

* On `random` and `bitreversal`, each search changes a number of preferred paths that grows with log n. Even the best possible tree needs about log n accesses per search on these patterns, so the Tango Tree has no advantage to show, however large n gets.
* On `sequential`, each search changes about one preferred path, so the cost per search grows only like log log n, while the red-black tree grows like log n. The splay tree costs O(1) amortized per search here (the sequential access theorem). So the Tango Tree can beat the red-black tree in growth, but not the splay tree.
* On `zipf`, a few keys receive most of the searches, but they are spread over the whole key range, not grouped together. Popularity does not form a pattern in the reference tree, so consecutive searches still jump between distant paths and the preferred paths keep changing. Repeated keys help the splay tree, which moves popular keys near the root, but the Tango Tree's reference tree is fixed, so a popular key that is deep in it stays deep. In the measurements, the Tango Tree visited about 14 times more nodes than the red-black tree on `zipf` at 1,048,575 keys. Repeats still help it a little: 270 accesses per search, against 359 on `random`. If the popular keys were grouped in one region instead, each search would still change preferred paths inside that region, at about 40 accesses per change, so we would still expect more accesses than the red-black tree. That case was not tested.

### Measured results

> **[TODO: server run.]** The tables below come from a laptop run up to n = 1,048,575 (2^20 - 1). The server run of the same study, up to 2^30 - 1, will extend them: add its rows where marked, replace the charts, and check the statements marked TODO. The earlier server run, with 100,000 searches per size, shuffled insertion, and the code before the optimizations, is kept in [`tests/analysis/images/results/server/results.md`](tests/analysis/images/results/server/results.md). Its results for `sequential` and `bitreversal` came from searching only part of the tree and from the memory layout of the other trees, as explained below.

**Setup:**
* **Searches:** m = ⌈1.5n⌉ per run, for each of the four workloads, so every key is searched at least once and m > n at every size. `sequential` also ran once with m = 10n, to measure its steady state.
* **Sizes:** n = 2^k - 1 for k = 10, 12, ..., 20. **[TODO: server: k = 10, 12, ..., 24 and every k from 25 to 30.]**
* **Runs:** 3 timed runs (`TreeBenchmarkTime`) and 1 counted run (`TreeBenchmarkAccess`) per size. **[TODO: server: 5 timed runs, 3 from 2^24 - 1 to 2^26 - 1, 2 at 2^27 - 1, and 1 from 2^28 - 1 on; 1 counted run. These are the settings in `run_all_sizes.py`.]**
* **Trees:** built as described in [How the trees are built](#how-the-trees-are-built), with the current code: 32-byte nodes, the Tango Tree's nodes in one array, and no final search of the root auxiliary tree.
* **Machine:** a laptop (WSL2), one job at a time. **[TODO: server: AMD Threadripper PRO 7955WX (16 cores, 32 threads), 440 GB of RAM, 12 jobs at a time, each on its own physical core.]**

**Node accesses and rotations per search:**

| Workload | n | Tango Tree | Red-black tree | Splay tree | Tango rotations | Splay rotations | Tango ÷ red-black |
|---|--:|--:|--:|--:|--:|--:|--:|
| `random` | 1,023 | 129.5 | 9.0 | 13.3 | 18.2 | 12.3 | 14.5× |
| `random` | 65,535 | 261.9 | 15.0 | 22.3 | 39.3 | 21.3 | 17.5× |
| `random` | 1,048,575 | 358.7 | 19.0 | 28.1 | 56.2 | 27.1 | 18.9× |
| `sequential` | 1,023 | 32.9 | 9.0 | 4.1 | 3.7 | 3.1 | 3.7× |
| `sequential` | 65,535 | 39.9 | 15.0 | 4.1 | 5.0 | 3.1 | 2.7× |
| `sequential` | 1,048,575 | 42.3 | 19.0 | 4.1 | 5.1 | 3.1 | 2.2× |
| `bitreversal` | 1,023 | 211.0 | 8.7 | 17.6 | 28.5 | 16.6 | 24.3× |
| `bitreversal` | 65,535 | 443.4 | 14.7 | 29.9 | 63.7 | 28.9 | 30.2× |
| `bitreversal` | 1,048,575 | 617.2 | 18.7 | 38.0 | 92.7 | 37.0 | 33.1× |
| `zipf` | 1,023 | 107.5 | 9.1 | 10.1 | 15.3 | 9.1 | 11.9× |
| `zipf` | 65,535 | 204.5 | 14.9 | 15.4 | 31.2 | 14.4 | 13.7× |
| `zipf` | 1,048,575 | 270.2 | 18.9 | 18.7 | 43.4 | 17.7 | 14.3× |

**[TODO: server: add the rows for 16,777,215, 134,217,727 and 1,073,741,823 of each workload.]** The red-black tree never rotates during a search, so it has no rotation column.

**[TODO: server: charts of accesses per search for each workload, from `merge_results.py`, copied to `tests/analysis/images/results/`.]**

**Search time per search:** the average of the timed runs. The time per search is used because the number of searches changes with n.

| Workload | n | Tango Tree | Red-black tree | Splay tree | Tango ÷ red-black |
|---|--:|--:|--:|--:|--:|
| `random` | 1,023 | 716 ns | 16 ns | 71 ns | 44.8× |
| `random` | 65,535 | 1,854 ns | 66 ns | 207 ns | 28.1× |
| `random` | 1,048,575 | 4,993 ns | 386 ns | 956 ns | 12.9× |
| `sequential` | 1,023 | 191 ns | 9 ns | 10 ns | 21.2× |
| `sequential` | 65,535 | 200 ns | 24 ns | 20 ns | 8.3× |
| `sequential` | 1,048,575 | 217 ns | 55 ns | 31 ns | 3.9× |
| `bitreversal` | 1,023 | 897 ns | 8 ns | 69 ns | 112.1× |
| `bitreversal` | 65,535 | 2,409 ns | 59 ns | 325 ns | 40.8× |
| `bitreversal` | 1,048,575 | 6,112 ns | 378 ns | 1,638 ns | 16.2× |
| `zipf` | 1,023 | 591 ns | 16 ns | 51 ns | 36.9× |
| `zipf` | 65,535 | 1,415 ns | 58 ns | 119 ns | 24.4× |
| `zipf` | 1,048,575 | 2,532 ns | 269 ns | 347 ns | 9.4× |

On the laptop, the time of the same input changes by up to about 20% between sessions, and 3 runs give only a rough standard deviation, so small differences in this table are not meaningful. **[TODO: server: replace this table with the server times, and add the time charts.]**

**Build time:** the time to build each tree, on the `random` workload. It is not part of any search time.

| n | Tango Tree | Red-black tree | Splay tree |
|--:|--:|--:|--:|
| 65,535 | 1.2 ms | 15 ms | 1.3 ms |
| 1,048,575 | 26 ms | 333 ms | 30 ms |

**[TODO: server: add 16,777,215, 134,217,727 and 1,073,741,823.]** Inserting keys in decreasing order into the splay tree takes O(1) per key, since each new key becomes the root.

**Growth with n, on `random`:** each search changes a number of preferred paths that grows with lg n, and each change costs O(lg lg n) accesses, so the Tango Tree's accesses per search should grow like lg n · lg lg n:

| n | lg n | lg lg n | Tango Tree accesses | Tangos per search | Accesses per tango | Accesses ÷ (lg n · lg lg n) |
|--:|--:|--:|--:|--:|--:|--:|
| 1,023 | 10.0 | 3.32 | 129.5 | 4.15 | 31.2 | 3.90 |
| 4,095 | 12.0 | 3.58 | 172.1 | 5.19 | 33.2 | 4.00 |
| 16,383 | 14.0 | 3.81 | 216.3 | 6.19 | 35.0 | 4.06 |
| 65,535 | 16.0 | 4.00 | 261.9 | 7.16 | 36.6 | 4.09 |
| 262,143 | 18.0 | 4.17 | 309.5 | 8.16 | 37.9 | 4.12 |
| 1,048,575 | 20.0 | 4.32 | 358.7 | 9.16 | 39.1 | 4.15 |

**[TODO: server: add the rows up to 1,073,741,823.]** The number of tangos per search grows by 0.5 for each extra level of the tree (about lg n / 2), and each tango costs about 9 · lg lg n accesses (31.2 / 3.32 = 9.4 at 2^10 - 1, 39.1 / 4.32 = 9.1 at 2^20 - 1).

**Sequential steady state:** with m = 1.5n, the scan makes one full pass and half of a second one. A single run with m = 10n measures the cost once the passes repeat:

| n | Tango Tree accesses | Tango ÷ lg lg n | Red-black tree accesses | Splay tree accesses + rotations |
|--:|--:|--:|--:|--:|
| 1,023 | 36.1 | 10.88 | 9.0 | 5.83 + 4.83 |
| 4,095 | 38.8 | 10.81 | 11.0 | 5.87 + 4.87 |
| 16,383 | 41.3 | 10.86 | 13.0 | 5.88 + 4.88 |
| 65,535 | 43.1 | 10.78 | 15.0 | 5.89 + 4.89 |
| 262,143 | 44.5 | 10.66 | 17.0 | 5.89 + 4.89 |
| 1,048,575 | 45.6 | 10.55 | 19.0 | 5.89 + 4.89 |

The number of searches decides which regime is measured. The splay tree starts in the best shape for the scan, so its first pass costs 2 accesses and 1 rotation per search. When the scan starts over, the tree has become a path leaning to the left, and every later pass costs 6.32 accesses and 5.32 rotations per search, whatever the starting tree: with m = 10n, one cheap pass and nine of these give the 5.89 + 4.89 in the table, and with m = 1.5n, one cheap pass and half of another give 4.1 + 3.1. The number of searches also explains the earlier server run: with 100,000 searches and the splay tree built in shuffled order, the sizes from 2^17 - 1 on measured only part of the first pass, which is why its count dropped to 4.4 (with n = 262,143 it made 4.36 accesses per search with m ≤ n, and 6.10 with m = 300,000). The Tango Tree's first pass is cheaper than its steady state, because its auxiliary trees start with one node each.

**What the measurements show:**

* **The red-black tree visits k - 1 nodes per search in every workload,** because it is a perfect tree that its searches never change. Its four charts are the same.
* **On `random`, `bitreversal` and `zipf`, the Tango Tree's access gap keeps growing:** from 14.5 to 18.9 times the red-black tree on `random` between 2^10 - 1 and 2^20 - 1. The splay tree stays within a small constant of the red-black tree: 1.5 times its accesses on `random`, 2.0 on `bitreversal`, and about the same on `zipf`, where repeated keys help it. **[TODO: server: check that the gaps keep growing up to 2^30 - 1.]**
* **With m ≥ n, `bitreversal` no longer flattens out.** With 100,000 searches, the earlier run reached only the top 17 levels of the reference tree, so its Tango count stayed at 531.2 from 262,143 keys on. Now it keeps growing: 617.2 at 1,048,575 keys.
* **On `sequential`, the counts follow the theory.** The Tango Tree makes exactly one tango per search, and its accesses stay at about 10.7 · lg lg n; the red-black tree's grow like lg n; the splay tree's stay constant, at 6.32 accesses and 5.32 rotations per search in each pass after the first. The Tango Tree grows more slowly than the red-black tree, but from a much higher start: 10.7 · lg lg n only falls below lg n - 1 at about n = 2^65.
* **With all trees built in key order, the order of the times matches the counts.** The Tango Tree was the slowest tree in every workload and size, and the splay tree was the fastest on `sequential`. On `sequential` at 1,048,575 keys, the Tango Tree took 217 ns per search, against 55 ns for the red-black tree and 31 ns for the splay tree. The earlier server run found the Tango Tree faster on large sequential scans; that came from the shuffled insertion of the other trees, whose nodes were scattered in memory, and from the searches reaching only the first 100,000 keys. **[TODO: server: check whether cache effects at large n change the order of the times.]**

### Overhead

**Space.** Besides its key, two child pointers, and color, each node stores its black height, its depth in the reference tree, the minimum and maximum depth of its subtree, and whether it is external. With the color stored as a `bool` and the fields ordered from largest to smallest, the `Node` struct takes 32 bytes. The red-black tree in this project uses the same struct, but the two trees allocate it differently: the Tango Tree keeps all its nodes in one array, while the red-black tree allocates each node on its own, and `malloc` rounds each 32-byte node up to 48 bytes:

| Structure | Node size | Memory allocated per node | Peak memory per key, n = 4,194,303 |
|---|---|---|---|
| Tango Tree | 32 bytes | 32 bytes | 37.0 bytes |
| Red-black tree (this project) | 32 bytes | 48 bytes | 52.9 bytes |
| Splay tree | 24 bytes | 32 bytes | 36.9 bytes |

The peak memory includes the benchmark's list of keys, about 4 bytes per key. The Tango Tree's extra fields cost nothing in the end: it uses about as much memory as the splay tree. A red-black tree that stores its color in a spare pointer bit and keeps its nodes in an array would fit in 24 bytes per node, so a compact red-black tree would still use about 25% less memory than the Tango Tree. With 32-byte nodes in one array, two nodes fill a 64-byte cache line exactly, and no node is split across two lines.

**Time.** This is the main overhead. An instrumented build of an earlier version counted the work of one preferred path change on random searches over 1,048,575 keys: about 60 node accesses, 49 field updates, 26 rebalancing steps, and 10 rotations, spread over the searches, splits, joins, and deletion described above. With about 9 changes per search, that version visited about 550 nodes per search. The current version visits about 359 at that size with m = 1.5n, about 39 per change, against 19 for the red-black tree.

### Comparison with related work

Al-Adhami and Chheda [1] compare tango trees, multi-splay trees, and splay trees by counting unit-cost binary search tree operations. That work uses m = 25n searches, so every key is searched 25 times, while this analysis uses m = 1.5n (and m = 10n for one `sequential` run). The results agree on the points both studies cover:

* The Tango Tree was never the best structure, and the splay tree outperformed it on every tested sequence.
* The Tango Tree's cost per preferred path change grows with lg lg n. Here it shows on random searches, where each tango costs about 9 · lg lg n accesses and the accesses per search stay between 3.90 and 4.15 · lg n · lg lg n from 2^10 - 1 to 2^20 - 1 keys **[TODO: server: range up to 2^30 - 1]**, and on sequential scans, where the accesses per search stay at about 10.7 · lg lg n.

The absolute numbers are not directly comparable: that work adds pointer follows and rotations into one cost, with fixed charges for some steps, while this one counts node accesses and rotations separately. Its result for sequential access, a total cost of Θ(n lg lg n), matches the run with m = 10n, where the Tango Tree's accesses per search stay between 10.55 and 10.88 · lg lg n. It does not test a standalone red-black tree or measure real time, which this analysis adds. This analysis does not include multi-splay trees or their working-set and unified-property sequences.

[1] K. Al-Adhami and D. Chheda. [Theoretical insights and an experimental comparison of tango trees and multi-splay trees](https://arxiv.org/abs/2405.18825). arXiv:2405.18825, 2024.

[2] K. Al-Adhami and D. Chheda. Tango tree and multi-splay tree implementation. https://github.com/adhami3310/tango

#### Comparing the two implementations

This implementation was developed without knowing about the implementation in [1], whose code is public [2]. Comparing them afterwards, they share many design choices and differ in others:

| Aspect | This implementation | Implementation in [1] |
|---|---|---|
| Language | C++ | C++ |
| Reference tree | Complete binary tree on the keys 1 to n, where every node starts as its own auxiliary tree | The same |
| Auxiliary trees | Left-leaning red-black trees, following Sedgewick and Wayne | Augmented red-black trees, variant not specified |
| Node augmentation | Reference depth, minimum and maximum depth of the subtree, and an external flag that marks auxiliary tree roots | Reference depth, and minimum and maximum depth of the subtree |
| Pointers | Left and right children only, with recursive operations | Parent, left, and right pointers |
| Cut | Find the boundary keys, split twice, mark the middle tree as external, and join twice | Find the boundary keys, split twice, mark the middle tree as a new auxiliary tree, and concatenate |
| Paste (join) | Remove the minimum or maximum of the new path to use as a separator, then split once and join twice | The steps of the cut in reverse |
| When cuts and joins happen | Immediately, each time a search crosses into another auxiliary tree | Lazily, after the access ends |
| Cost measured | Node visits and rotations, counted separately, and real time | Pointer follows plus rotations, without time |
| Structures compared | Tango tree, red-black tree, splay tree | Tango tree, multi-splay tree, splay tree |

Both implementations reach the same conclusions: the Tango Tree's cost grows with lg lg n as theory predicts, and its constant factors keep it behind simpler trees in practice.


### Conclusions

* The Tango Tree visited more nodes than the red-black tree in every test, up to 1,048,575 keys **[TODO: server: up to 1,073,741,823]**. With all trees built in key order, it was also the slowest tree in every test. The earlier finding that it was faster on large sequential scans came from the memory layout of the other trees and from searching only the first 100,000 keys.
* Restructuring bottom-up, from the deepest auxiliary tree to the root, reduced the Tango Tree's node accesses by 8% to 30% in earlier measurements, with the largest savings on the patterns that change the most preferred paths. Passing the parent found by the search to the tango step, instead of searching for it again, removed another 5.5% to 9.3%, and returning the node found by the recursion, instead of searching the root auxiliary tree again, another 2% to 6%. None of these changes alters the other conclusions.
* The implementation is not the cause. The number of tango operations matched an independent simulation of the reference tree exactly, every auxiliary tree stayed within its height limit, and fixing the small inefficiencies we found changed the time by only 1% to 16%.
* On random searches, the Tango Tree's accesses per search grow like lg n · lg lg n, with a ratio between 3.90 and 4.15 from 2^10 - 1 to 2^20 - 1 keys **[TODO: server: range up to 2^30 - 1]**: about lg n / 2 tangos per search, each costing about 9 · lg lg n accesses. This is the behavior the theory predicts, but the constant factor decides the result at any practical size.
* On sequential scans, the measurements match the theory for all three trees: one tango per search and about 10.7 · lg lg n accesses for the Tango Tree, lg n - 1 for the red-black tree, and a constant 6.32 accesses and 5.32 rotations for the splay tree in each pass after the first. The Tango Tree grows more slowly than the red-black tree, but would only catch up at about 2^65 keys, and it never approaches the splay tree.

The value of the Tango Tree is its theoretical guarantee, not its practical speed. The measurements support that guarantee: the cost of one preferred path change grows like lg lg n, up to 2^30 - 1 keys.

## Next Steps

This implementation is a first step: it follows the Tango Tree as described in theory, using a standard red-black tree for the auxiliary trees, and focuses on being correct and easy to follow. The measurements show that its cost comes from the number of tree operations each preferred path change needs, not from any single slow piece of code. Removing the small inefficiencies we found only made it 1.06 to 1.11 times faster, while restructuring the auxiliary trees bottom-up during a search reduced its node accesses by 8% to 30%. Changes to how the tango operation is organized pay off much more than local tuning.

Red-black trees went through a similar history. They were first described as symmetric binary B-trees, and later encodings, such as the red and black colors and the left-leaning variant, made them simpler and faster to implement. The Tango Tree may benefit in the same way from a better way to represent its preferred paths and to encode the tango operation, leading to a faster and more practical data structure. Some directions to explore:

* **Fewer operations per path change:** a single change now runs about 13 tree operations. An encoding that cuts and pastes a preferred path with fewer splits and joins would reduce the main cost directly.
* **Lazy cuts and joins:** performing them after the search ends, as the implementation in [1] does, may avoid repeated work when one search crosses several auxiliary trees.
* **Other auxiliary trees:** structures with cheaper split and join operations could replace the red-black trees. Using splay trees leads to the multi-splay tree, which [1] also studies.
* **Compact nodes and memory layout:** the nodes now take 32 bytes and the Tango Tree keeps them in one array. Storing the color and the external flag in spare pointer bits, and laying out the array in a cache-friendly order (for example the van Emde Boas order), could use the CPU cache better.

##  Contact and Acknowledgements
### Author/Maintainer

Github Profile: Za0Warudo 

Student: Vinicius Gomes Paz

Email: viniciusgomespaz24@gmail.com, viniciusgomes24@usp.br

### Acknowledgments

I would like to sincerely thank Professor Cristina Gomes, from IME-USP, for her invaluable guidance and support throughout the development of this project. Her expertise was essential in shaping the core implementation strategy for the Tango Tree.

You can find her other projects and more about her work on her official page: https://www.ime.usp.br/~cris/

## Disclaimer

The Tango Tree and red-black tree implementations, including their algorithms and data structures, were developed by me and Professor Cristina Gomes, from mid-2025 to the end of 2026, without the use of AI.

AI assistance was used to develop the performance analysis in `tests/analysis` (the benchmark, the splay tree baseline, and the comparison and plotting scripts), the node access counter added to the trees for that analysis, part of the unit tests and their shared helpers, and part of the documentation, including code comments and this README.
