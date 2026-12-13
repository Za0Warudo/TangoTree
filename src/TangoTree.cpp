/**
 * @file TangoTree.cpp
 *
 * @author Zawarudo (@zawarudo)
 *
 * @brief Implements the tango tree interface defined in TangoTree.h. A search can restructure the tree using the tango operation, which cuts and pastes
 * preferred paths based on the structure of the reference tree. This implementation is designed to be clear and correct, with each preferred path stored in a
 * red-black auxiliary tree.
 *
 * @version 2.2
 * @date 2026-03-22
 * @copyright Copyright (c) 2026
 */

// includes.
#include "TangoTree.h"
#include "RedBlackTree.h"
#include <iostream>

void showRec(Node *root, int indent = 0);

/* Auxiliary functions. */

/**
 * @brief Recursively builds a tango tree with the keys in the range [l, r], following the shape of a complete reference tree. If the range is empty, returns
 * the nil node. Otherwise, chooses the middle key that keeps the reference tree complete and builds the left and right subtrees around it.
 *
 * @param nodes The array that holds the tree's nodes. It must have room for every key of the range, so that adding a node never moves the others.
 * @param l The left bound of the range of keys.
 * @param r The right bound of the range of keys.
 * @param depth The depth, in the reference tree, of the root of this range.
 * @return The root node of the built tree.
 *
 * @note Every node is built as a black, external node, so each one starts as its own auxiliary tree.
 * @note Time Complexity: O(N), where N is the number of keys in the range.
 */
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

/**
 * @brief Finds the predecessor, in the given auxiliary subtree, of the smallest key with reference tree depth at least the given depth.
 *
 * @param h The subtree root node.
 * @param depth The minimum reference tree depth.
 * @return The predecessor key, or -1 if there is no smaller key in the subtree.
 *
 * @note Precondition: The subtree must contain a node with reference tree depth at least the given depth.
 * @note Time Complexity: O(log(N)), where N is the number of nodes in the subtree.
 */
int predecessor(Node *h, int depth) {
  if (!h->left->isExternal && h->left->maxDepth >= depth)
    return predecessor(h->left, depth);
  if (h->depth >= depth)
    return h->left->isExternal ? -1 : max(h->left)->key;
  int p = predecessor(h->right, depth);
  return p == -1 ? h->key : p;
}

/**
 * @brief Finds the successor, in the given auxiliary subtree, of the largest key with reference tree depth at least the given depth.
 *
 * @param h The subtree root node.
 * @param depth The minimum reference tree depth.
 * @return The successor key, or -1 if there is no greater key in the subtree.
 *
 * @note Precondition: The subtree must contain a node with reference tree depth at least the given depth.
 * @note Time Complexity: O(log(N)), where N is the number of nodes in the subtree.
 */
int successor(Node *h, int depth) {
  if (!h->right->isExternal && h->right->maxDepth >= depth)
    return successor(h->right, depth);
  if (h->depth >= depth)
    return h->right->isExternal ? -1 : min(h->right)->key;
  int s = successor(h->left, depth);
  return s == -1 ? h->key : s;
}

/**
 * @brief Cuts the nodes with reference tree depth at least the given depth from the root preferred path. The removed nodes form a new auxiliary tree, which
 * stays linked below the root preferred path as an external node, so no keys are lost.
 *
 * @param root The tango tree root node.
 * @param depth The minimum reference tree depth of the nodes to remove.
 * @return The new tango tree root after removing the nodes.
 *
 * @note Precondition: The root preferred path must contain a node with reference tree depth at least the given depth.
 * @note Time Complexity: O(log(N)), where N is the number of nodes in the root preferred path.
 */
Node *cut(Node *root, int depth) {
  int pred = predecessor(root, depth);
  int succ = successor(root, depth);

  // Split the root into tl (< pred), xl (= pred), tm (> pred and < succ), xr (= succ), and tr (> succ). Some of them may be the nil node, if no key in the tree
  // satisfies the condition.

  Node *tl = Node::nil;
  Node *xl = Node::nil;
  Node *tm = root;

  if (pred > -1)
    std::tie(tl, xl, tm) = split(root, pred);

  Node *xr = Node::nil;
  Node *tr = Node::nil;

  if (succ > -1)
    std::tie(tm, xr, tr) = split(tm, succ);

  // Mark tm as external and join the trees, ensuring that tm is not in the root preferred path anymore.

  tm->isExternal = true;
  tm->blackHeight = -1;

  Node *t = tm;

  if (xl != Node::nil)
    t = join(tl, xl, tm);

  if (xr != Node::nil)
    t = join(t, xr, tr);

  return t;
}

/**
 * @brief Pastes the given auxiliary tree into the root preferred path.
 *
 * @param root The tango tree root node.
 * @param q The root node of the auxiliary tree to insert.
 * @param p The parent of q, which is the last node seen in the root preferred path before reaching q.
 * @return The new tango tree root after inserting the auxiliary tree.
 *
 * @note Precondition: All the reference tree depths in the root preferred path must be smaller than the minimum reference tree depth in q.
 * @note Time Complexity: O(log(N)), where N is the number of nodes in the root preferred path and in q.
 */
Node *paste(Node *root, Node *q, Node *p) {
  q->isExternal = false;
  update(q);     // Update the fields of q, since it is not an external node anymore.
  if (p->left == q) {
    auto [min, qq] = deleteMin(q);
    p->left = min->left;
    auto [tl, pp, tr] = split(root, p->key);
    Node *taux = join(qq, pp, tr);
    root = join(tl, min, taux);
  } else {
    auto [max, qq] = deleteMax(q);
    p->right = max->right;
    auto [tl, pp, tr] = split(root, p->key);
    Node *taux = join(tl, pp, qq);
    root = join(taux, max, tr);
  }
  return root;
}

/**
 * @brief Performs the tango operation, the core of the tango tree. Cuts the nodes that are not in the new root preferred path anymore, if there are any, and
 * pastes the given auxiliary tree into the root preferred path.
 *
 * @param root The tango tree root node.
 * @param q The root node of the auxiliary tree to insert into the root preferred path.
 * @return The new tango tree root after the tango operation.
 *
 * @note Precondition: q must be an external node directly below the root preferred path.
 * @note Time Complexity: O(log(N)), where N is the number of nodes in the tree.
 */
Node *tango(Node *root, Node *q, Node *p) {
  if (root->maxDepth >= q->minDepth) {
    root = cut(root, q->minDepth);                   // Remove all the keys that are not in the preferred path anymore.
    std::tie(p, q) = parentSearch(root, q->key);     // Find the last node seen in the root preferred path before reaching q and q.
  }
  root = paste(root, q, p);     // Insert the new keys into the root preferred path.
  return root;
}

/* Debug functions. */

/**
 * @brief Recursively prints the given subtree sideways, with the right subtree on top. Each node is printed with its key, whether it is external (E) or
 * internal (I), its black height, and its color.
 *
 * @param root The subtree root node.
 * @param indent The indentation of the current node, in spaces.
 *
 * @note Time Complexity: O(N), where N is the number of nodes in the subtree, including the nodes of the auxiliary trees below it.
 */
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

/**
 * @brief Treats h as an internal auxiliary tree root and, if the key lies in an auxiliary tree below it, first restructures that tree recursively and then
 * tangos it into h. The new root of h's auxiliary tree is still marked internal; the caller decides whether to mark it external again.
 * @param h The subtree root node.
 * @param key The key to search for in the subtree.
 * @return The new subtree root after the search and possible restructuring, and the node with the key (the nil node if the key is not in the tree).
 */
std::pair<Node *, Node *> searchRecTango(Node *h, int key) {
  if (h == Node::nil)
    return {h, h};

  h->isExternal = false;
  update(h);     // recompute fields.

  auto [p, q] = parentSearch(h, key);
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