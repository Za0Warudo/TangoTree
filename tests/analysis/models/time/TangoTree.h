#ifndef TANGOTREE_H
#define TANGOTREE_H

// Analysis model of includes/TangoTree.h. Keep in sync with the project version.

// includes. //
#include "RedBlackTree.h"
#include <vector>

class TangoTree {
public:
  Node *root;     // The Tango Tree's root node. It is better to be a private member, but it is public for testing purposes.
  int size;       // The size of the Tango Tree.

  std::vector<Node> nodes;     // Every node of the tree, in one array: 32 bytes each, with no allocation overhead per node.

  TangoTree(int n);

  // A copy would point into the other tree's nodes, so the tree can only be moved, which keeps its array.
  TangoTree(const TangoTree &) = delete;
  TangoTree &operator=(const TangoTree &) = delete;
  TangoTree(TangoTree &&) = default;
  TangoTree &operator=(TangoTree &&) = default;

  // Operations. //

  Node *search(int key);

  bool contains(int key);

  int getSize();

  void show();
};

#endif     // TANGOTREE_H