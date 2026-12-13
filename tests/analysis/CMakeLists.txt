cmake_minimum_required(VERSION 3.14)

# The benchmark compiles its own copies of the trees, in models/: the same algorithms as src/ and includes/, plus the
# node access counters. The project's sources stay free of analysis code. The copies are always optimized, whatever
# build type the project is configured with.
function(add_tree_benchmark name)
  add_executable(${name}
    TreeBenchmark.cpp
    ${CMAKE_CURRENT_SOURCE_DIR}/models/RedBlackTree.cpp
    ${CMAKE_CURRENT_SOURCE_DIR}/models/TangoTree.cpp
  )
  target_include_directories(${name} PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/models)
  target_compile_definitions(${name} PRIVATE NDEBUG)
  target_compile_options(${name} PRIVATE -O2)
endfunction()

# Measures the time, without the cost of counting.
add_tree_benchmark(TreeBenchmark)

# Counts the node accesses. Its times are not used.
add_tree_benchmark(TreeBenchmarkCounted)
target_compile_definitions(TreeBenchmarkCounted PRIVATE COUNT_NODE_ACCESSES)
