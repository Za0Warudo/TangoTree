# Tree models for the analysis

The benchmark (`../TreeBenchmark.cpp`) measures copies of the trees, kept here. The project's sources in `src/` and `includes/` have no analysis code. Each copy has the same algorithm as the project:

* `RedBlackTree.h`, `RedBlackTree.cpp`: the left-leaning red-black tree.
* `TangoTree.h`, `TangoTree.cpp`: the Tango Tree.
* `SplayTree.h`: the splay tree. It exists only here and is used for comparison.

Each subfolder is used for one kind of measurement:

| Folder | Measures | Builds | Prints |
|---|---|---|---|
| `time/` | Time. The code has no counters, so nothing slows it down. | `TreeBenchmarkTime` | `build_ms search_ms found` |
| `access/` | Operation counts. The code is the same as `time/`, plus counters for node accesses, rotations, splits, joins, tango operations, and the accesses of the descent to the key alone (search accesses). | `TreeBenchmarkAccess` | `found accesses rotations splits joins tangos search_accesses` |

The counts depend only on the searches, not on the machine, so the scripts repeat the timed runs (`--runs`, 10 by default) more than the counted runs (`--access-runs`, 1 by default).

## Keeping the copies in sync

A change to a tree must be made in both folders, and match the project version.

* `time/` is `access/` with every counter line removed: the `COUNT_*` macros, the counter variables, and the `countedSplit`/`countedJoin`/`countedParentSearch` wrappers, whose calls become plain `split`/`join`/`parentSearch`.
* Ignoring comments, the code in `time/` should match `src/` line for line.
