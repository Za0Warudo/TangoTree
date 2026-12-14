cmake_minimum_required(VERSION 3.14)

# The benchmark compiles its own copies of the trees, the same algorithms as src/ and includes/, in two versions:
#  - models/time/: no analysis code at all, to measure the time.
#  - models/access/: the same code plus the counters (node accesses, rotations, splits, joins, tangos).
# The project's sources stay free of analysis code. Both are always optimized, whatever build type the project uses.
function(add_tree_benchmark name models)
  add_executable(${name}
    TreeBenchmark.cpp
    ${CMAKE_CURRENT_SOURCE_DIR}/models/${models}/RedBlackTree.cpp
    ${CMAKE_CURRENT_SOURCE_DIR}/models/${models}/TangoTree.cpp
  )
  target_include_directories(${name} PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/models/${models})
  target_compile_definitions(${name} PRIVATE NDEBUG)
  target_compile_options(${name} PRIVATE -O2)
endfunction()

# Measures the time. Prints: build_ms search_ms found
add_tree_benchmark(TreeBenchmarkTime time)

# Counts the operations. Prints: found accesses rotations splits joins tangos
add_tree_benchmark(TreeBenchmarkAccess access)
target_compile_definitions(TreeBenchmarkAccess PRIVATE MEASURE_ACCESSES)
