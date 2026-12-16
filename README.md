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

The results below come from a run on a server, up to n = 1,073,741,823 (2^30 - 1). All the tables, charts and CSV files are in [`tests/analysis/images/results/server_1.5n/`](tests/analysis/images/results/server_1.5n/results.md). The earlier server run, with 100,000 searches per size, shuffled insertion, and the code before the optimizations, is kept in [`tests/analysis/images/results/server/results.md`](tests/analysis/images/results/server/results.md). Its results for `sequential` and `bitreversal` came from searching only part of the tree and from the memory layout of the other trees, as explained below.

**Setup:**
* **Searches:** m = ⌈1.5n⌉ per run, for each of the four workloads, so every key is searched at least once and m > n at every size. `sequential` also ran once with m = 10n on a laptop, to measure its steady state.
* **Sizes:** n = 2^k - 1 for k = 10, 12, ..., 24 and every k from 25 to 30.
* **Runs:** 1 counted run (`TreeBenchmarkAccess`) per size, and 5 timed runs (`TreeBenchmarkTime`) up to 2^22 - 1, 3 from 2^24 - 1 to 2^26 - 1, 2 at 2^27 - 1, and 1 from 2^28 - 1 on. These are the settings in `run_all_sizes.py`.
* **Trees:** built as described in [How the trees are built](#how-the-trees-are-built), with the current code: 32-byte nodes, the Tango Tree's nodes in one array, and no final search of the root auxiliary tree.
* **Machine:** AMD Threadripper PRO 7955WX (16 cores, 32 threads), 440 GB of RAM, 12 jobs at a time, each on its own physical core.

The counts do not depend on the machine: the server's counts match a laptop run of the same study exactly, at every size both ran (up to 2^20 - 1). The times do. The jobs share the CPU's last-level cache and the memory bandwidth, and the small sizes ran next to the largest ones, which use up to 127 GB each. A small tree that would fit in the cache then loses its nodes to the other jobs, and the time of the same input changed by up to 5 times between runs up to 2^20 - 1, mostly for the red-black tree. The times from 2^10 - 1 to 2^22 - 1 were therefore measured again on the server, with nothing else running, and 10 timed runs per size. The time tables below come in two parts: the sizes up to 2^22 - 1 from that run alone, and the sizes from 2^22 - 1 on from the run with 12 jobs.

**Node accesses and rotations per search:** "Tango search only" is the part of the Tango Tree's accesses spent descending to the key (`parentSearch` in `searchRecTango`), without the work of the tango operations.

| Workload | n | Tango Tree | Tango search only | Red-black tree | Splay tree | Tango rotations | Splay rotations | Tango ÷ red-black |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| `random` | 1,023 | 129.5 | 17.4 | 9.0 | 13.3 | 18.2 | 12.3 | 14.5× |
| `random` | 65,535 | 261.9 | 32.4 | 15.0 | 22.3 | 39.3 | 21.3 | 17.5× |
| `random` | 1,048,575 | 358.7 | 43.4 | 19.0 | 28.1 | 56.2 | 27.1 | 18.9× |
| `random` | 16,777,215 | 460.5 | 54.9 | 23.0 | 34.0 | 72.8 | 33.0 | 20.0× |
| `random` | 134,217,727 | 540.5 | 63.8 | 26.0 | 38.3 | 85.7 | 37.3 | 20.8× |
| `random` | 1,073,741,823 | 623.5 | 73.0 | 29.0 | 42.7 | 99.5 | 41.7 | 21.5× |
| `sequential` | 1,023 | 32.9 | 6.0 | 9.0 | 4.1 | 3.7 | 3.1 | 3.7× |
| `sequential` | 65,535 | 39.9 | 6.7 | 15.0 | 4.1 | 5.0 | 3.1 | 2.7× |
| `sequential` | 1,048,575 | 42.3 | 7.2 | 19.0 | 4.1 | 5.1 | 3.1 | 2.2× |
| `sequential` | 16,777,215 | 44.7 | 7.5 | 23.0 | 4.1 | 5.3 | 3.1 | 1.9× |
| `sequential` | 134,217,727 | 46.6 | 7.7 | 26.0 | 4.1 | 5.7 | 3.1 | 1.8× |
| `sequential` | 1,073,741,823 | 48.6 | 7.9 | 29.0 | 4.1 | 6.2 | 3.1 | 1.7× |
| `bitreversal` | 1,023 | 211.0 | 29.1 | 8.7 | 17.6 | 28.5 | 16.6 | 24.3× |
| `bitreversal` | 65,535 | 443.4 | 57.9 | 14.7 | 29.9 | 63.7 | 28.9 | 30.2× |
| `bitreversal` | 1,048,575 | 617.2 | 79.7 | 18.7 | 38.0 | 92.7 | 37.0 | 33.1× |
| `bitreversal` | 16,777,215 | 802.5 | 102.5 | 22.7 | 46.0 | 121.7 | 45.0 | 35.4× |
| `bitreversal` | 134,217,727 | 948.8 | 120.5 | 25.7 | 52.0 | 143.3 | 51.0 | 37.0× |
| `bitreversal` | 1,073,741,823 | 1,100.5 | 138.8 | 28.7 | 58.0 | 167.9 | 57.0 | 38.4× |
| `zipf` | 1,023 | 107.5 | 14.8 | 9.1 | 10.1 | 15.3 | 9.1 | 11.9× |
| `zipf` | 65,535 | 204.5 | 25.8 | 14.9 | 15.4 | 31.2 | 14.4 | 13.7× |
| `zipf` | 1,048,575 | 270.2 | 33.3 | 18.9 | 18.7 | 43.4 | 17.7 | 14.3× |
| `zipf` | 16,777,215 | 337.2 | 40.9 | 23.0 | 21.9 | 54.5 | 20.9 | 14.7× |
| `zipf` | 134,217,727 | 388.5 | 46.6 | 26.0 | 24.3 | 62.9 | 23.3 | 14.9× |
| `zipf` | 1,073,741,823 | 441.7 | 52.5 | 29.1 | 26.7 | 71.7 | 25.7 | 15.2× |

The red-black tree never rotates during a search, so it has no rotation column. In the other trees every access is part of the search, so only the Tango Tree has a "search only" column.

The chart below adds accesses and rotations for each tree, as the cost model of [1] does (solid lines), with the accesses alone as dashed lines and the Tango Tree's search accesses as a dotted line:

![Accesses and rotations per search, all workloads](tests/analysis/images/results/server_1.5n/cost_accesses_rotations.png)

The accesses per search of each workload, with all sizes, are in `<workload>_accesses.png` in the same folder.

**Search time per search:** the average of the timed runs. The time per search is used because the number of searches changes with n.

Small sizes, measured alone, with 10 timed runs each:

| Workload | n | Tango Tree | Red-black tree | Splay tree | Tango ÷ red-black |
|---|--:|--:|--:|--:|--:|
| `random` | 1,023 | 584 ns | 12 ns | 52 ns | 48.7× |
| `random` | 65,535 | 1,213 ns | 44 ns | 122 ns | 27.6× |
| `random` | 1,048,575 | 2,061 ns | 260 ns | 402 ns | 7.9× |
| `random` | 4,194,303 | 2,969 ns | 488 ns | 862 ns | 6.1× |
| `sequential` | 1,023 | 130 ns | 6 ns | 9 ns | 21.7× |
| `sequential` | 65,535 | 136 ns | 12 ns | 11 ns | 11.3× |
| `sequential` | 1,048,575 | 138 ns | 39 ns | 20 ns | 3.5× |
| `sequential` | 4,194,303 | 140 ns | 48 ns | 26 ns | 2.9× |
| `bitreversal` | 1,023 | 769 ns | 6 ns | 52 ns | 128.2× |
| `bitreversal` | 65,535 | 1,819 ns | 52 ns | 181 ns | 35.0× |
| `bitreversal` | 1,048,575 | 3,071 ns | 278 ns | 782 ns | 11.0× |
| `bitreversal` | 4,194,303 | 4,620 ns | 491 ns | 1,429 ns | 9.4× |
| `zipf` | 1,023 | 479 ns | 12 ns | 38 ns | 39.9× |
| `zipf` | 65,535 | 961 ns | 41 ns | 77 ns | 23.4× |
| `zipf` | 1,048,575 | 1,495 ns | 186 ns | 195 ns | 8.0× |
| `zipf` | 4,194,303 | 1,951 ns | 341 ns | 352 ns | 5.7× |

With nothing else running, the runs of the same input differ by at most 1.5 times for the Tango Tree and the splay tree, apart from the splay tree's 9 ns searches at 1,023 keys. The red-black tree still had a few slow runs at 65,535 and 262,143 keys. One run took 223 ns per search on `random` at 262,143 keys, against 92 to 104 ns for the other nine, so the median of that input is 97 ns, against an average of 110 ns. The charts of this run are in [`tests/analysis/images/results/server_1.5n/alone/`](tests/analysis/images/results/server_1.5n/alone/).

![Time per search on random searches, small sizes measured alone](tests/analysis/images/results/server_1.5n/alone/random_time_per_search.png)

Large sizes, measured with 12 jobs at a time:

| Workload | n | Tango Tree | Red-black tree | Splay tree | Tango ÷ red-black | Timed runs |
|---|--:|--:|--:|--:|--:|--:|
| `random` | 4,194,303 | 3,998 ns | 599 ns | 1,153 ns | 6.7× | 5 |
| `random` | 16,777,215 | 5,283 ns | 729 ns | 1,647 ns | 7.2× | 3 |
| `random` | 67,108,863 | 6,483 ns | 1,061 ns | 2,300 ns | 6.1× | 3 |
| `random` | 268,435,455 | 8,251 ns | 1,310 ns | 2,796 ns | 6.3× | 1 |
| `random` | 1,073,741,823 | 9,504 ns | 1,951 ns | 3,508 ns | 4.9× | 1 |
| `sequential` | 4,194,303 | 153 ns | 53 ns | 27 ns | 2.9× | 5 |
| `sequential` | 16,777,215 | 156 ns | 68 ns | 29 ns | 2.3× | 3 |
| `sequential` | 67,108,863 | 158 ns | 84 ns | 29 ns | 1.9× | 3 |
| `sequential` | 268,435,455 | 162 ns | 100 ns | 28 ns | 1.6× | 1 |
| `sequential` | 1,073,741,823 | 173 ns | 111 ns | 28 ns | 1.6× | 1 |
| `bitreversal` | 4,194,303 | 5,986 ns | 568 ns | 1,872 ns | 10.5× | 5 |
| `bitreversal` | 16,777,215 | 8,011 ns | 717 ns | 2,693 ns | 11.2× | 3 |
| `bitreversal` | 67,108,863 | 9,967 ns | 890 ns | 3,516 ns | 11.2× | 3 |
| `bitreversal` | 268,435,455 | 12,551 ns | 1,754 ns | 4,183 ns | 7.2× | 1 |
| `bitreversal` | 1,073,741,823 | 15,894 ns | 1,526 ns | 5,417 ns | 10.4× | 1 |
| `zipf` | 4,194,303 | 2,603 ns | 478 ns | 495 ns | 5.4× | 5 |
| `zipf` | 16,777,215 | 3,282 ns | 683 ns | 725 ns | 4.8× | 3 |
| `zipf` | 67,108,863 | 3,829 ns | 886 ns | 921 ns | 4.3× | 3 |
| `zipf` | 268,435,455 | 4,930 ns | 1,158 ns | 1,229 ns | 4.3× | 1 |
| `zipf` | 1,073,741,823 | 5,498 ns | 1,505 ns | 1,495 ns | 3.7× | 1 |

Sharing the machine with 11 other jobs makes every search slower. At 4,194,303 keys, which both runs measured, the times measured alone are 0.71 to 0.86 of the times with 12 jobs on `random`, `bitreversal` and `zipf`, and 0.91 to 0.96 on `sequential`. The Tango Tree slows down a little more than the red-black tree, so the Tango ÷ red-black column is about 10% higher with 12 jobs (6.7× against 6.1× on `random`). Times from the two parts of the table should not be compared directly; the ratios within each part can be. From 2^28 - 1 on there is a single timed run per size, so its times are only indicative. For example, the red-black tree's 1,754 ns on `bitreversal` at 268,435,455 keys is higher than its 1,526 ns at 1,073,741,823, which cannot be a real trend. The charts `<workload>_time_per_search.png` in the same folder show all the sizes, with the standard deviation as a shaded area.

![Time per search on random searches](tests/analysis/images/results/server_1.5n/random_time_per_search.png)

**Build time:** the time to build each tree, on the `random` workload. It is not part of any search time.

| n | Tango Tree | Red-black tree | Splay tree |
|--:|--:|--:|--:|
| 4,194,303 | 25 ms | 924 ms | 98 ms |
| 16,777,215 | 166 ms | 4.0 s | 374 ms |
| 134,217,727 | 1.1 s | 38.7 s | 2.9 s |
| 1,073,741,823 | 8.2 s | 6.7 min | 21.9 s |

Inserting keys in decreasing order into the splay tree takes O(1) per key, since each new key becomes the root. The Tango Tree is built directly, without insertions, and the red-black tree pays O(lg n) per insertion.

**Growth with n, on `random`:** each search changes a number of preferred paths that grows with lg n, and each change costs O(lg lg n) accesses, so the Tango Tree's accesses per search should grow like lg n · lg lg n. The descent to the key crosses one auxiliary tree more than the number of tangos, and each auxiliary tree has a height of about lg lg n, so the search accesses alone should be close to (tangos + 1) · lg lg n:

| n | lg n | lg lg n | Tango Tree accesses | Tangos per search | Accesses per tango | Accesses ÷ (lg n · lg lg n) | Search accesses | Search ÷ ((tangos + 1) · lg lg n) |
|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1,023 | 10.0 | 3.32 | 129.5 | 4.15 | 31.2 | 3.90 | 17.4 | 1.02 |
| 4,095 | 12.0 | 3.58 | 172.1 | 5.19 | 33.2 | 4.00 | 22.3 | 1.01 |
| 16,383 | 14.0 | 3.81 | 216.3 | 6.19 | 35.0 | 4.06 | 27.3 | 1.00 |
| 65,535 | 16.0 | 4.00 | 261.9 | 7.16 | 36.6 | 4.09 | 32.4 | 0.99 |
| 262,143 | 18.0 | 4.17 | 309.5 | 8.16 | 37.9 | 4.12 | 37.8 | 0.99 |
| 1,048,575 | 20.0 | 4.32 | 358.7 | 9.16 | 39.1 | 4.15 | 43.4 | 0.99 |
| 4,194,303 | 22.0 | 4.46 | 408.9 | 10.16 | 40.2 | 4.17 | 49.1 | 0.99 |
| 16,777,215 | 24.0 | 4.58 | 460.5 | 11.16 | 41.3 | 4.19 | 54.9 | 0.98 |
| 33,554,431 | 25.0 | 4.64 | 486.8 | 11.66 | 41.7 | 4.19 | 57.8 | 0.98 |
| 67,108,863 | 26.0 | 4.70 | 513.5 | 12.16 | 42.2 | 4.20 | 60.8 | 0.98 |
| 134,217,727 | 27.0 | 4.75 | 540.5 | 12.66 | 42.7 | 4.21 | 63.8 | 0.98 |
| 268,435,455 | 28.0 | 4.81 | 567.8 | 13.16 | 43.1 | 4.22 | 66.9 | 0.98 |
| 536,870,911 | 29.0 | 4.86 | 595.5 | 13.66 | 43.6 | 4.23 | 69.9 | 0.98 |
| 1,073,741,823 | 30.0 | 4.91 | 623.5 | 14.16 | 44.0 | 4.24 | 73.0 | 0.98 |

The number of tangos per search grows by 0.5 for each extra level of the tree (about lg n / 2), and each tango costs about 9 · lg lg n accesses (31.2 / 3.32 = 9.4 at 2^10 - 1, 44.0 / 4.91 = 9.0 at 2^30 - 1). The ratio to lg n · lg lg n stays between 3.90 and 4.24 over the whole range, from a thousand to a billion keys. The search accesses alone match (tangos + 1) · lg lg n within 2% at every size, and the same holds on `bitreversal` (0.99 to 1.01) and `zipf` (1.03 to 1.04). So only about 12% of the Tango Tree's accesses find the key; the other 88% maintain the preferred paths.

**Sequential steady state:** with m = 1.5n, the scan makes one full pass and half of a second one. A single run with m = 10n, on a laptop (the counts do not depend on the machine), measures the cost once the passes repeat:

| n | Tango Tree accesses | Tango ÷ lg lg n | Red-black tree accesses | Splay tree accesses + rotations |
|--:|--:|--:|--:|--:|
| 1,023 | 36.1 | 10.88 | 9.0 | 5.83 + 4.83 |
| 4,095 | 38.8 | 10.81 | 11.0 | 5.87 + 4.87 |
| 16,383 | 41.3 | 10.86 | 13.0 | 5.88 + 4.88 |
| 65,535 | 43.1 | 10.78 | 15.0 | 5.89 + 4.89 |
| 262,143 | 44.5 | 10.66 | 17.0 | 5.89 + 4.89 |
| 1,048,575 | 45.6 | 10.55 | 19.0 | 5.89 + 4.89 |

The number of searches decides which regime is measured. The splay tree starts in the best shape for the scan, so its first pass costs 2 accesses and 1 rotation per search. When the scan starts over, the tree has become a path leaning to the left, and every later pass costs 6.32 accesses and 5.32 rotations per search, whatever the starting tree: with m = 10n, one cheap pass and nine of these give the 5.89 + 4.89 in the table, and with m = 1.5n, one cheap pass and half of another give 4.1 + 3.1. The number of searches also explains the earlier server run: with 100,000 searches and the splay tree built in shuffled order, the sizes from 2^17 - 1 on measured only part of the first pass, which is why its count dropped to 4.4 (with n = 262,143 it made 4.36 accesses per search with m ≤ n, and 6.10 with m = 300,000). The Tango Tree's first pass is cheaper than its steady state, because its auxiliary trees start with one node each. With m = 1.5n, its accesses stay at about 9.8 to 9.9 · lg lg n up to 2^30 - 1.

**What the measurements show:**

* **The red-black tree visits k - 1 nodes per search in every workload,** because it is a perfect tree that its searches never change. Its four charts are the same.
* **On `random`, `bitreversal` and `zipf`, the Tango Tree's access gap keeps growing up to 2^30 - 1:** from 14.5 to 21.5 times the red-black tree on `random`, from 24.3 to 38.4 on `bitreversal`, and from 11.9 to 15.2 on `zipf`. The splay tree stays within a small constant of the red-black tree: 1.5 times its accesses on `random`, 2.0 on `bitreversal`, and 0.9 on `zipf`, where repeated keys help it.
* **With m ≥ n, `bitreversal` no longer flattens out.** With 100,000 searches, the earlier run reached only the top 17 levels of the reference tree, so its Tango count stayed at 531.2 from 262,143 keys on. Now it keeps growing, up to 1,100.5 at 2^30 - 1.
* **On `sequential`, the counts follow the theory.** The Tango Tree makes exactly one tango per search at every size, and its accesses stay at about 10.7 · lg lg n in the steady state; the red-black tree's grow like lg n; the splay tree's stay constant, at 6.32 accesses and 5.32 rotations per search in each pass after the first. The Tango Tree grows more slowly than the red-black tree, but from a much higher start: its gap falls from 3.7 to 1.7 times the red-black tree between 2^10 - 1 and 2^30 - 1, and 10.7 · lg lg n only falls below lg n - 1 at about n = 2^65.
* **Finding the key is cheap; maintaining the preferred paths is not.** The Tango Tree's search accesses alone are (tangos + 1) · lg lg n, as the theory predicts. On `sequential` they are fewer than the red-black tree's at every size (7.9 against 29.0 at 2^30 - 1) and about the same as the splay tree's accesses and rotations (7.2). Everything else, about 85% of the accesses, is the work of the tango operations: the predecessor and successor searches, splits and joins. On `random` and `bitreversal`, even the search alone visits more nodes than the red-black tree, since about lg n / 2 tangos times lg lg n is more than lg n.
* **The Tango Tree was the slowest tree in every workload and size,** with all trees built in key order, in both parts of the time measurements. The splay tree was the fastest on `sequential`, and the red-black and splay trees took about the same time on `zipf` at 2^30 - 1. The earlier server run found the Tango Tree faster on large sequential scans; that came from the shuffled insertion of the other trees, whose nodes were scattered in memory, and from the searches reaching only the first 100,000 keys.
* **The time gap shrinks while the access gap grows.** On `random`, measured alone, the Tango Tree took 48.7 times the red-black tree's time at 1,023 keys and 6.1 times at 4,194,303, while its access ratio grew from 14.5 to 19.5. With 12 jobs, at 2^30 - 1, it made 21.5 times the red-black tree's accesses but took only 4.9 times its time; on `sequential`, 1.7 times the accesses and 1.6 times the time. Counting accesses treats every access as costing the same, but the time depends mostly on how many of them miss the CPU cache. Most of the Tango Tree's extra accesses go back to the same few nodes in one search: the predecessor, successor, splits and joins of one tango all walk down the same auxiliary tree, whose nodes are still in the cache. A red-black tree search visits different nodes, and in a large tree the nodes near the bottom are rarely in the cache. As n grows, the cache misses, which all trees pay, take a larger share of the time, and the Tango Tree's extra in-cache work a smaller one. The Tango Tree's nodes are also kept in one array of 32-byte nodes, while the other trees allocate each node on its own, which helps it a little more. The gap still never closes.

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
* The Tango Tree's cost per preferred path change grows with lg lg n. Here it shows on random searches, where each tango costs about 9 · lg lg n accesses and the accesses per search stay between 3.90 and 4.24 · lg n · lg lg n from 2^10 - 1 to 2^30 - 1 keys, and on sequential scans, where the accesses per search stay at about 10.7 · lg lg n.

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

* The Tango Tree visited more nodes than the red-black tree in every test, up to 1,073,741,823 keys. With all trees built in key order, it was also the slowest tree in every test, although the time gap shrinks as n grows (on `random`, from 6.7 times the red-black tree at 2^22 - 1 to 4.9 times at 2^30 - 1), because its extra accesses mostly hit the CPU cache. The earlier finding that it was faster on large sequential scans came from the memory layout of the other trees and from searching only the first 100,000 keys.
* Restructuring bottom-up, from the deepest auxiliary tree to the root, reduced the Tango Tree's node accesses by 8% to 30% in earlier measurements, with the largest savings on the patterns that change the most preferred paths. Passing the parent found by the search to the tango step, instead of searching for it again, removed another 5.5% to 9.3%, and returning the node found by the recursion, instead of searching the root auxiliary tree again, another 2% to 6%. None of these changes alters the other conclusions.
* The implementation is not the cause. The number of tango operations matched an independent simulation of the reference tree exactly, every auxiliary tree stayed within its height limit, and fixing the small inefficiencies we found changed the time by only 1% to 16%.
* On random searches, the Tango Tree's accesses per search grow like lg n · lg lg n, with a ratio between 3.90 and 4.24 from 2^10 - 1 to 2^30 - 1 keys: about lg n / 2 tangos per search, each costing about 9 · lg lg n accesses. Only about 12% of these accesses find the key, (tangos + 1) · lg lg n of them; the rest maintain the preferred paths. This is the behavior the theory predicts, but the constant factor decides the result at any practical size.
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
