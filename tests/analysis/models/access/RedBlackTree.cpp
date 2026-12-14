// Analysis model of src/RedBlackTree.cpp, with node access counting. Keep in sync with the project version.

// includes.
#include "RedBlackTree.h"

Node *Node::nil = [] {
  Node *n = new Node(-1, -1, nullptr, nullptr, -1, true);
  n->left = n->right = n;
  n->minDepth = SHORT_MAX;
  n->maxDepth = SHORT_MIN;
  return n;
}();     // Initialize the nil node.

long long nodeAccessCount = 0, rotationCount = 0, splitCount = 0, joinCount = 0, tangoCount = 0, searchAccessCount = 0;

/* Headers of auxiliary functions. */

Node *balance(Node *h);
Node *rotateLeft(Node *h);
Node *rotateRight(Node *h);
Node *moveRedLeft(Node *h);
Node *moveRedRight(Node *h);
Node *cleanUp(Node *h);

/* NewInnerNode. */

Node *newInnerNode(int key, int depth, Node *left, Node *right) { return new Node(key, depth, left, right, 0, false); }

/* NewExternalNode. */

Node *newExternalNode(int key, int depth, Node *left, Node *right) { return new Node(key, depth, left, right, -1, true); }

/* Search. */

Node *searchRec(Node *h, int key) {
  COUNT_NODE_ACCESS(h);
  if (h->isExternal || h->key == key)
    return h;
  if (key < h->key)
    return searchRec(h->left, key);
  else
    return searchRec(h->right, key);
}

Node *search(Node *h, int key) { return searchRec(h, key); }

/* ParentSearch. */

std::pair<Node *, Node *> parentSearchRec(Node *h, int key, Node *parent = Node::nil) {
  COUNT_NODE_ACCESS(h);
  if (h->isExternal || h->key == key)
    return {parent, h};
  if (key < h->key)
    return parentSearchRec(h->left, key, h);
  else
    return parentSearchRec(h->right, key, h);
}

std::pair<Node *, Node *> parentSearch(Node *h, int key) { return parentSearchRec(h, key); }

/* Insert. */

Node *insertRec(Node *h, int key) {
  if (h->isExternal)
    return newInnerNode(key);
  if (key < h->key)
    h->left = insertRec(h->left, key);
  else if (key > h->key)
    h->right = insertRec(h->right, key);
  else
    return h;
  return balance(h);
}

Node *insert(Node *root, int key) {
  root = insertRec(root, key);
  root->color = BLACK;     // Ensure that the tree root is always black after insertion.
  return root;
}

/* Join. */

Node *joinRec(Node *leftTree, Node *x, Node *rightTree) {
  if (leftTree->blackHeight > rightTree->blackHeight) {
    COUNT_NODE_ACCESS(leftTree);
    leftTree->right = joinRec(leftTree->right, x, rightTree);
    return balance(leftTree);
  }
  if (leftTree->blackHeight < rightTree->blackHeight) {
    COUNT_NODE_ACCESS(rightTree);
    rightTree->left = joinRec(leftTree, x, rightTree->left);
    return balance(rightTree);
  }
  COUNT_NODE_ACCESS(x);
  x->left = leftTree;
  x->right = rightTree;
  x->color = RED;
  return balance(x);
}

Node *join(Node *leftTree, Node *x, Node *rightTree) {
  Node *y = joinRec(leftTree, x, rightTree);
  y->color = BLACK;     // Ensure the new root of the joined tree is black.

  return y;
}

/* Split. */

std::tuple<Node *, Node *, Node *> splitRec(Node *h, int key) {
  COUNT_NODE_ACCESS(h);
  if (key < h->key) {
    auto [left, x, right] = splitRec(h->left, key);
    return {left, x, join(right, h, h->right)};
  }
  if (key > h->key) {
    auto [left, x, right] = splitRec(h->right, key);
    h->left->color = BLACK;     // Ensure the left child of h is black before joining.
    return {join(h->left, h, left), x, right};
  }

  Node *left = h->left;
  Node *right = h->right;
  left->color = BLACK;     // Ensure that the left subtree root is black.
  return {left, h, right};
}

std::tuple<Node *, Node *, Node *> split(Node *h, int key) {
  auto [l, x, r] = splitRec(h, key);
  return {l, cleanUp(x), r};
}

/* DeleteMin. */

std::pair<Node *, Node *> deleteMinRec(Node *h) {
  COUNT_NODE_ACCESS(h);
  if (h->left->isExternal)
    return {h, h->right};     // If the left child of h is external, then h is the minimum node, so we return its right child as the new subtree root.
  if (h->left->color == BLACK && h->left->left->color == BLACK)
    h = moveRedLeft(h);
  auto [min, x] = deleteMinRec(h->left);
  h->left = x;
  return {min, balance(h)};
}

std::pair<Node *, Node *> deleteMin(Node *root) {
  if (root->left->color == BLACK)
    root->color = RED;     // Ensure that the root or its left child is red before deleting the minimum.
  auto [min, h] = deleteMinRec(root);
  h->color = BLACK;
  min->color = BLACK;
  return {min, h};
}

/* DeleteMax. */

std::pair<Node *, Node *> deleteMaxRec(Node *h) {
  COUNT_NODE_ACCESS(h);
  if (!h->left->isExternal && h->left->color == RED)
    h = rotateRight(h);
  if (h->right->isExternal)
    return {h, h->left};     // If the right child of h is external, then h is the maximum node, so we return its left child as the new subtree root.
  if (h->right->color == BLACK && h->right->left->color == BLACK)
    h = moveRedRight(h);
  auto [max, x] = deleteMaxRec(h->right);
  h->right = x;
  return {max, balance(h)};
}

std::pair<Node *, Node *> deleteMax(Node *root) {
  if (root->left->color == BLACK)
    root->color = RED;
  auto [max, h] = deleteMaxRec(root);
  h->color = BLACK;
  max->color = BLACK;
  return {max, h};
}

/* Min. */

Node *min(Node *root) {
  COUNT_NODE_ACCESS(root);
  while (!root->left->isExternal) {
    root = root->left;
    COUNT_NODE_ACCESS(root);
  }

  return root;
}

/* Max. */

Node *max(Node *root) {
  COUNT_NODE_ACCESS(root);
  while (!root->right->isExternal) {
    root = root->right;
    COUNT_NODE_ACCESS(root);
  }

  return root;
}

/* Keys. */

void keysRec(Node *root, std::vector<int> &result) {
  if (root != Node::nil) {
    keysRec(root->left, result);
    result.push_back(root->key);
    keysRec(root->right, result);
  }
}

std::vector<int> keys(Node *root) {
  std::vector<int> result;
  keysRec(root, result);
  return result;
}

/* Update. */

void update(Node *h) {

  if (h->isExternal) {
    h->blackHeight = -1;
    h->minDepth = SHORT_MAX;
    h->maxDepth = SHORT_MIN;
  } else {
    h->blackHeight = std::max(h->left->blackHeight + (h->left->color == BLACK ? 1 : 0), h->right->blackHeight + 1);
    h->minDepth = std::min(std::min(h->left->isExternal ? SHORT_MAX : h->left->minDepth, h->right->isExternal ? SHORT_MAX : h->right->minDepth), h->depth);
    h->maxDepth = std::max(std::max(h->left->isExternal ? SHORT_MIN : h->left->maxDepth, h->right->isExternal ? SHORT_MIN : h->right->maxDepth), h->depth);
  }
}

/* Auxiliary functions definitions. */

Node *rotateLeft(Node *h) {
  COUNT_ROTATION();
  Node *x = h->right;
  h->right = x->left;
  x->left = h;
  x->color = h->color;
  h->color = RED;
  update(h);     // Update the properties of h after rotation.
  update(x);     // Update the properties of x after rotation.
  return x;
}

Node *rotateRight(Node *h) {
  COUNT_ROTATION();
  Node *x = h->left;
  h->left = x->right;
  x->right = h;
  x->color = h->color;
  h->color = RED;
  update(h);     // Update the properties of h after rotation.
  update(x);     // Update the properties of x after rotation.
  return x;
}

Node *flipColors(Node *h) {
  bool c = h->color;
  h->color = h->left->color;
  h->left->color = h->right->color = c;
  return h;
}

Node *balance(Node *h) {
  if (h->right->color == RED)
    h = rotateLeft(h);     // Fix right-leaning red link.
  if (h->left->color == RED && h->left->left->color == RED)
    h = rotateRight(h);     // Fix two reds in a row on the left.
  if (h->left->color == RED && h->right->color == RED)
    h = flipColors(h);     // Split 4-node.

  update(h);
  return h;
}

Node *moveRedLeft(Node *h) {
  h = flipColors(h);
  if (h->right->left->color == RED) {
    h->right = rotateRight(h->right);
    h = rotateLeft(h);
    h = flipColors(h);
  }
  return h;
}

Node *moveRedRight(Node *h) {
  h = flipColors(h);
  if (h->left->left->color == RED) {
    h = rotateRight(h);
    h = flipColors(h);
  }
  return h;
}

Node *cleanUp(Node *h) {
  if (!h->isExternal) {
    h->left = Node::nil;
    h->right = Node::nil;
    h->color = BLACK;
    update(h);
  }
  return h;
}