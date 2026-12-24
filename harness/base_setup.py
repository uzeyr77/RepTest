"""The base setup: what NeetCode's Python editor provides without an import.

Measured 2026-12-13 by printing globals() from inside a submission on NeetCode
(Group Anagrams and Binary Tree Right Side View). Python 3.14.2. Keep this exactly
in step with NeetCode: no wider, no narrower. A name NeetCode doesn't provide must
fail here too (RepCount-notes/2026-12-13-harness-matches-neetcode.md).
"""

BASE_SETUP = """\
from typing import Dict, List, Optional, Protocol, Set
from collections import *
from itertools import *
from copy import deepcopy
import ast, collections, heapq, math, re, sys, traceback
"""

# Added only for problems that use them, as NeetCode does. Defined as on LeetCode;
# NeetCode's constructors are not yet confirmed (see the decision note).
TREE_NODE = """\
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right
"""

LIST_NODE = """\
class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next
"""

# Copy List with Random Pointer and Clone Graph both call their class Node.
RANDOM_NODE = """\
class Node:
    def __init__(self, x: int, next: 'Node' = None, random: 'Node' = None):
        self.val = int(x)
        self.next = next
        self.random = random
"""

GRAPH_NODE = """\
class Node:
    def __init__(self, val = 0, neighbors = None):
        self.val = val
        self.neighbors = neighbors if neighbors is not None else []
"""

INTERVAL = """\
class Interval(object):
    def __init__(self, start, end):
        self.start = start
        self.end = end
"""

# Construct Quad Tree, as NeetCode's starter code defines it.
QUAD_NODE = """\
class Node:
    def __init__(self, val=False, isLeaf=False, topLeft=None, topRight=None, bottomLeft=None, bottomRight=None):
        self.val = val
        self.isLeaf = isLeaf
        self.topLeft = topLeft
        self.topRight = topRight
        self.bottomLeft = bottomLeft
        self.bottomRight = bottomRight
"""

# Find in Mountain Array's interface. LeetCode also caps get() at 100 calls; that cap
# isn't enforced, since NeetCode's isn't confirmed.
MOUNTAIN_ARRAY = """\
class MountainArray:
    def __init__(self, values):
        self._values = list(values)
    def get(self, index: int) -> int:
        return self._values[index]
    def length(self) -> int:
        return len(self._values)
"""

CLASSES = {"TreeNode": TREE_NODE, "ListNode": LIST_NODE, "RandomNode": RANDOM_NODE,
           "GraphNode": GRAPH_NODE, "Interval": INTERVAL, "QuadNode": QUAD_NODE,
           "MountainArray": MOUNTAIN_ARRAY}
