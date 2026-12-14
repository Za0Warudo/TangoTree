#ifndef TANGOTREE_H
#define TANGOTREE_H

/**
 * @file TangoTree.h
 *
 * @author Zawarudo (@zawarudo)
 *
 * @brief A header file for the Tango Tree data structure implementation in c++.
 * The implementation includes a Tango Tree class that supports a constructor method and a containing method.
 * A Tango Tree is a self-adjusting binary search tree that operates based on a reference tree and performs operations
 * based on the structure of the reference tree. The Tango Tree supports efficient search operations and can be used in
 * various applications where dynamic data structures are required.
 *
 * The Tango Tree has a fundamental importance in the field of data structures and algorithms, particularly in the
 * context of dynamic trees and self-adjusting data structures. It was the first data structure to achieve a concrete
 * partial result in the dynamic optimality conjecture, which states that there exists a binary search tree that can
 * perform any sequence of search operations in time proportional to the optimal offline binary search tree for that
 * sequence.
 *
 * @version 1.0
 * @date 2026-03-15
 */

// includes. //
#include "RedBlackTree.h"
#include <vector>

/**
 * @brief A class representing a Tango Tree data structure. A Tango Tree is a self-adjusting binary search tree that
 * operates based in a reference tree and performs operations based on the structure of the reference tree. The Tango
 * Tree supports efficient search operations and can be used in various applications where dynamic data structures are
 * required.
 */
class TangoTree {
public:
  Node *root;     // The Tango Tree's root node. It is better to be a private member, but it is public for testing purposes.
  int size;       // The size of the Tango Tree.

  std::vector<Node> nodes;     // Every node of the tree, in one array: 32 bytes each, with no allocation overhead per node.

  /**
   * @brief Construct a new Tango Tree object
   * @param n The number of nodes in the reference tree. The constructor will build a Tango Tree based on a reference
   * tree with n nodes (1 to n).
   */
  TangoTree(int n);

  // A copy would point into the other tree's nodes, so the tree can only be moved, which keeps its array.
  TangoTree(const TangoTree &) = delete;
  TangoTree &operator=(const TangoTree &) = delete;
  TangoTree(TangoTree &&) = default;
  TangoTree &operator=(TangoTree &&) = default;

  // Operations. //

  /**
   * @brief Searches for the given key in the Tango Tree. The search can modify the current tree struct using the Tango
   * operation. See search in Tango reference.
   *
   * @param key The key to search for in the Tango Tree.
   * @return A pointer to the node with the given key if found, or the nil node otherwise.
   */
  Node *search(int key);

  /**
   * @brief Checks if the Tango Tree contains the given key. This operation performs a search for the specified key, so
   * it can also modify the current tree struct.
   *
   * @param key The key to search for in the Tango Tree.
   * @return true if the key is found in the Tango Tree, false otherwise.
   */
  bool contains(int key);

  /**
   * @brief Gets the size of the Tango Tree.
   * @return The number of nodes in the Tango Tree.
   */
  int getSize();

  /**
   * @brief Prints the Tango Tree in a human-readable format. This method is useful for debugging and visualization
   * purposes, allowing users to see the structure of the Tango Tree and understand how the nodes are arranged.
   */
  void show();
};

#endif     // TANGOTREE_H