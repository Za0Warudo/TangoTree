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

  TangoTree(int n);

  // Operations. //

  Node *search(int key);

  bool contains(int key);

  int getSize();

  void show();
};

#endif     // TANGOTREE_H