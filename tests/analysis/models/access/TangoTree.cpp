// Analysis model of src/TangoTree.cpp, with node access counting. Keep in sync with the project version.

// includes.
#include "TangoTree.h"
#include "RedBlackTree.h"
#include <iostream>

void showRec(Node *root, int indent = 0);

/* Auxiliary functions. */

// Builds the complete reference tree on [l, r]; every node starts as its own (external) auxiliary tree.
Node *buildTango(std::vector<Node> &nodes, int l, int r, int depth = 0) {
  if (l > r)
    return Node::nil;

  int n = r - l + 1;

  // Calculate the greatest power of 2 less than or equal to n: p = 2^(floor(log2(n))).
  int p = 1;
  while (p * 2 <= n)
    p <<= 1;
  int s = n - (p - 1);
  int m;

  if (s > p / 2) {
    m = l + p - 1;
  } else {
    m = l + (p / 2) - 1 + s;
  }

  Node *left = buildTango(nodes, l, m - 1, depth + 1);
  Node *right = buildTango(nodes, m + 1, r, depth + 1);
  // The same node as newExternalNode(m, depth, left, right), but taken from the tree's array instead of its own allocation.
  nodes.emplace_back(m, depth, left, right, -1, true);
  return &nodes.back();
}

// Predecessor of the smallest key with reference depth >= depth, or -1.
int predecessor(Node *h, int depth) {
  COUNT_NODE_ACCESS(h);
  if (!h->left->isExternal && h->left->maxDepth >= depth)
    return predecessor(h->left, depth);
  if (h->depth >= depth)
    return h->left->isExternal ? -1 : max(h->left)->key;
  int p = predecessor(h->right, depth);
  return p == -1 ? h->key : p;
}

// Successor of the largest key with reference depth >= depth, or -1.
int successor(Node *h, int depth) {
  COUNT_NODE_ACCESS(h);
  if (!h->right->isExternal && h->right->maxDepth >= depth)
    return successor(h->right, depth);
  if (h->depth >= depth)
    return h->right->isExternal ? -1 : min(h->right)->key;
  int s = successor(h->left, depth);
  return s == -1 ? h->key : s;
}

// split and join as called by the tango operation, counted for the analysis.
static std::tuple<Node *, Node *, Node *> countedSplit(Node *h, int key) {
  COUNT_SPLIT();
  return split(h, key);
}

static Node *countedJoin(Node *leftTree, Node *x, Node *rightTree) {
  COUNT_JOIN();
  return join(leftTree, x, rightTree);
}

// parentSearch as called by the descent of searchRecTango, with its accesses also added to searchAccessCount.
static std::pair<Node *, Node *> countedParentSearch(Node *h, int key) {
  long long before = nodeAccessCount;
  auto result = parentSearch(h, key);
  searchAccessCount += nodeAccessCount - before;
  return result;
}

// Cuts the nodes with reference depth >= depth out of the root path; they become an external auxiliary tree.
Node *cut(Node *root, int depth) {
  int pred = predecessor(root, depth);
  int succ = successor(root, depth);

  // Split the root into tl (< pred), xl (= pred), tm (> pred and < succ), xr (= succ), and tr (> succ). Some of them may be the nil node, if no key in the tree
  // satisfies the condition.

  Node *tl = Node::nil;
  Node *xl = Node::nil;
  Node *tm = root;

  if (pred > -1)
    std::tie(tl, xl, tm) = countedSplit(root, pred);

  Node *xr = Node::nil;
  Node *tr = Node::nil;

  if (succ > -1)
    std::tie(tm, xr, tr) = countedSplit(tm, succ);

  // Mark tm as external and join the trees, ensuring that tm is not in the root preferred path anymore.

  tm->isExternal = true;
  tm->blackHeight = -1;

  Node *t = tm;

  if (xl != Node::nil)
    t = countedJoin(tl, xl, tm);

  if (xr != Node::nil)
    t = countedJoin(t, xr, tr);

  return t;
}

// Merges the auxiliary tree q (child of p) into the root path.
Node *paste(Node *root, Node *q, Node *p) {
  q->isExternal = false;
  update(q);     // Update the fields of q, since it is not an external node anymore.
  if (p->left == q) {
    auto [min, qq] = deleteMin(q);
    p->left = min->left;
    auto [tl, pp, tr] = countedSplit(root, p->key);
    Node *taux = countedJoin(qq, pp, tr);
    root = countedJoin(tl, min, taux);
  } else {
    auto [max, qq] = deleteMax(q);
    p->right = max->right;
    auto [tl, pp, tr] = countedSplit(root, p->key);
    Node *taux = countedJoin(tl, pp, qq);
    root = countedJoin(taux, max, tr);
  }
  return root;
}

// Tango operation: cut the old preferred path below q's parent if needed, then paste q.
Node *tango(Node *root, Node *q, Node *p) {
  COUNT_TANGO();
  if (root->maxDepth >= q->minDepth) {
    root = cut(root, q->minDepth);                   // Remove all the keys that are not in the preferred path anymore.
    std::tie(p, q) = parentSearch(root, q->key);     // Find the last node seen in the root preferred path before reaching q and q.
  }
  root = paste(root, q, p);     // Insert the new keys into the root preferred path.
  return root;
}

/* Debug functions. */

void showRec(Node *root, int indent) {
  if (root == Node::nil)
    return;
  showRec(root->right, indent + 4);
  std::cout << std::string(indent, ' ');
  std::cout << '(' << root->key << ',' << (root->isExternal ? "E" : "I") << ", " << root->blackHeight << ", " << (root->color == RED ? "RED" : "BLACK")
            << ")\n";
  showRec(root->left, indent + 4);
}

/* Tango tree operations. */

/* Constructor. */
TangoTree::TangoTree(int n) {
  nodes.reserve(n);     // Never grows past n, so the pointers to its nodes stay valid.
  root = buildTango(nodes, 1, n);
  root->isExternal = false;
  root->blackHeight = 0;
  size = n;
}

/* Get Size. */
int TangoTree::getSize() { return size; }

/* Show. */
void TangoTree::show() { showRec(root); }

// Bottom-up restructuring: fixes the deeper auxiliary tree that holds the key first, then tangos it into h.
std::pair<Node *, Node *> searchRecTango(Node *h, int key) {
  if (h == Node::nil)
    return {h, h};

  h->isExternal = false;
  update(h);     // recompute fields.

  auto [p, q] = countedParentSearch(h, key);
  if (q == Node::nil || !q->isExternal)     // Key found in h's auxiliary tree (q is its node), or not in the tree at all (q is nil).
    return {h, q};

  bool isLeft = p->left == q;

  auto [subtreeRoot, found] = searchRecTango(q, key);
  q = subtreeRoot;

  q->isExternal = true;
  q->blackHeight = -1;

  if (isLeft)
    p->left = q;
  else
    p->right = q;

  // The tangos only relink nodes, never copy them, so found is still the node with the key.
  return {tango(h, q, p), found};
}

/* Search. */
Node *TangoTree::search(int key) {
  Node *found;
  std::tie(root, found) = searchRecTango(root, key);
  return found;     // No need to search the root auxiliary tree again: the recursion already found the node.
}

/* Contains. */
bool TangoTree::contains(int key) { return search(key) != Node::nil; }