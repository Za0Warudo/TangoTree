#ifndef REDBLACKTREE_H
#define REDBLACKTREE_H

// Analysis model of includes/RedBlackTree.h: the same left-leaning red-black tree (auxiliary tree of the tango tree),
// without counters (the time copy; models/access/ has the counted one). Used only by TreeBenchmark.cpp. Keep the algorithm in sync with the project version.

// includes.
#include <tuple>
#include <vector>

// defines.
#define SHORT_MAX (short)32767      // maximum short number value.
#define SHORT_MIN (short)-32768     // minimum short number value.

enum Color { RED, BLACK };

struct Node {
  int key;     // The node key value.

  Node *left;      // The left child pointer.
  Node *right;     // The right child pointer.
  Color color;     // The node color (RED or BLACK).

  short blackHeight;     // Black height of the node in the red-black tree.

  // Tango tree specific fields.

  short depth;         // The node depth in the reference tree.
  short minDepth;      // The subtree min depth in the reference tree.
  short maxDepth;      // The subtree max depth in the reference tree.
  bool isExternal;     // Flag to indicate if the node is an external node (nil or another tree root).

  static Node *nil;     // Static pointer to the nil node, shared among all node instances.

  // Constructor.

  Node(int k, int d, Node *l, Node *r, int bh, bool ext)
      : key(k), left(l), right(r), color(ext ? BLACK : RED), blackHeight(bh), depth(d), minDepth(d), maxDepth(d), isExternal(ext) {}
};

// Red-black tree methods. //

Node *newInnerNode(int key, int depth = 0, Node *left = Node::nil, Node *right = Node::nil);

Node *newExternalNode(int key, int depth = 0, Node *left = Node::nil, Node *right = Node::nil);

Node *search(Node *root, int key);

std::pair<Node *, Node *> parentSearch(Node *root, int key);

Node *insert(Node *root, int key);

Node *join(Node *leftTree, Node *x, Node *rightTree);

std::tuple<Node *, Node *, Node *> split(Node *h, int key);

std::pair<Node *, Node *> deleteMin(Node *root);

std::pair<Node *, Node *> deleteMax(Node *root);

Node *min(Node *root);

Node *max(Node *root);

std::vector<int> keys(Node *root);

void update(Node *h);

#endif     // REDBLACKTREE_H