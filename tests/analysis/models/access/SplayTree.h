#ifndef SPLAYTREE_H
#define SPLAYTREE_H

// Recursive splay tree, used as a baseline by TreeBenchmark.cpp (single rotations, recursive splay, insert by splay and split).
// Nodes are never freed: each benchmark process measures one run and exits. The splay recursion can be as deep as the
// tree height (up to n), so the scripts raise the stack limit.

// Counts one visit per node on the search path; rotations are counted separately.
extern long long nodeAccessCount;
extern long long rotationCount;
#define COUNT_SPLAY_ACCESS() (++nodeAccessCount)
#define COUNT_SPLAY_ROTATION() (++rotationCount)

class SplayTree {
public:
  void insert(int key) {
    if (root == nullptr) {
      root = new Node{key, nullptr, nullptr};
      return;
    }

    root = splay(root, key);
    if (root->key == key)
      return;

    Node *x = new Node{key, nullptr, nullptr};
    if (key < root->key) {
      x->right = root;
      x->left = root->left;
      root->left = nullptr;
    } else {
      x->left = root;
      x->right = root->right;
      root->right = nullptr;
    }
    root = x;
  }

  bool contains(int key) {
    root = splay(root, key);
    return root != nullptr && root->key == key;
  }

private:
  struct Node {
    int key;
    Node *left;
    Node *right;
  };

  Node *root = nullptr;

  static Node *rotateRight(Node *h) {
    COUNT_SPLAY_ROTATION();
    Node *x = h->left;
    h->left = x->right;
    x->right = h;
    return x;
  }

  static Node *rotateLeft(Node *h) {
    COUNT_SPLAY_ROTATION();
    Node *x = h->right;
    h->right = x->left;
    x->left = h;
    return x;
  }

  static Node *splay(Node *h, int key) {
    if (h == nullptr)
      return h;

    COUNT_SPLAY_ACCESS();
    if (h->key == key)
      return h;

    if (key < h->key) {
      if (h->left == nullptr)
        return h;

      COUNT_SPLAY_ACCESS();
      if (key < h->left->key) {     // Zig-zig: the key is in the left subtree of the left child.
        h->left->left = splay(h->left->left, key);
        h = rotateRight(h);
      } else if (key > h->left->key) {     // Zig-zag: the key is in the right subtree of the left child.
        h->left->right = splay(h->left->right, key);
        if (h->left->right != nullptr)
          h->left = rotateLeft(h->left);
      }

      return h->left == nullptr ? h : rotateRight(h);
    }

    if (h->right == nullptr)
      return h;

    COUNT_SPLAY_ACCESS();
    if (key < h->right->key) {     // Zag-zig: the key is in the left subtree of the right child.
      h->right->left = splay(h->right->left, key);
      if (h->right->left != nullptr)
        h->right = rotateRight(h->right);
    } else if (key > h->right->key) {     // Zag-zag: the key is in the right subtree of the right child.
      h->right->right = splay(h->right->right, key);
      h = rotateLeft(h);
    }

    return h->right == nullptr ? h : rotateLeft(h);
  }
};

#endif     // SPLAYTREE_H
