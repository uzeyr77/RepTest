"""Turn test-case JSON into the objects NeetCode passes, and back.

Each kind in a test file's "args" or "returns" has a JSON form:

  tree               LeetCode level order: [1, null, 2, 3]
  linked_list        plain values: [1, 2, 3]
  linked_list_cycle  [values, pos]: the tail links to index pos (-1 for none), as on
                     LeetCode. Only the head is passed.
  linked_lists       a list of linked lists: [[1, 4], [2, 3]] (Merge K Sorted Lists)
  random_list        [[val, random_index or null], ...] (Copy List with Random Pointer)
  graph              adjacency list, node i + 1 at index i: [[2, 4], [1, 3], ...]
                     (Clone Graph). [] means no node; the node with val 1 is passed.
  intervals          [[start, end], ...] as Interval objects (Meeting Rooms)
  node_in_tree       an argument only: the value of a node inside the first argument's
                     tree, passed as that node (Lowest Common Ancestor)
  node_val           a return only: the returned node, compared by its val
  quad_tree          a return only: [[isLeaf, val], ...] in level order, 1 or 0 each,
                     with val null on a node that isn't a leaf (its val can be
                     anything) and a leaf's missing children left out (Construct Quad Tree)
  mountain_array     an argument only: values passed as a MountainArray with get(i) and
                     length() (Find in Mountain Array)

Nodes are made from the class in the submission's own namespace, so `isinstance`
checks and node construction in the submission work.
"""

from collections import deque
from typing import Any, Callable, Iterator, NamedTuple

MAX_NODES = 100_000  # stops a cycle in a returned structure from hanging the harness


class StructureCycle(Exception):
    """A returned list or tree has a cycle, or is impossibly large."""


# --- trees ---------------------------------------------------------------------------

def build_tree(values: list | None, TreeNode: type) -> Any:
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    queue = deque([root])
    i = 1
    while queue and i < len(values):
        node = queue.popleft()
        for side in ("left", "right"):
            if i < len(values):
                if values[i] is not None:
                    child = TreeNode(values[i])
                    setattr(node, side, child)
                    queue.append(child)
                i += 1
    return root


def tree_to_list(root: Any) -> list:
    out: list = []
    queue = deque([root])
    while queue:
        if len(out) > MAX_NODES:
            raise StructureCycle("tree")
        node = queue.popleft()
        if node is None:
            out.append(None)
            continue
        out.append(node.val)
        queue.append(node.left)
        queue.append(node.right)
    while out and out[-1] is None:
        out.pop()
    return out


def tree_nodes(root: Any) -> Iterator[Any]:
    stack, seen = [root], 0
    while stack:
        node = stack.pop()
        if node is None:
            continue
        seen += 1
        if seen > MAX_NODES:
            raise StructureCycle("tree")
        yield node
        stack.extend((node.left, node.right))


def find_in_tree(root: Any, value: Any) -> Any:
    """The node holding `value` (a node_in_tree argument). Test values are unique."""
    for node in tree_nodes(root):
        if node.val == value:
            return node
    raise ValueError(f"no node with value {value!r} in the tree")


def node_val(node: Any) -> Any:
    return None if node is None else node.val


# --- linked lists -----------------------------------------------------------------

def build_linked_list(values: list | None, ListNode: type) -> Any:
    head = None
    for v in reversed(values or []):
        node = ListNode(v)
        node.next = head
        head = node
    return head


def list_nodes(head: Any) -> Iterator[Any]:
    count = 0
    while head is not None:
        count += 1
        if count > MAX_NODES:
            raise StructureCycle("linked list")
        yield head
        head = head.next


def linked_list_to_list(head: Any) -> list:
    return [n.val for n in list_nodes(head)]


def build_cycle_list(spec: list, ListNode: type) -> Any:
    values, pos = spec
    head = build_linked_list(values, ListNode)
    if head is not None and pos is not None and pos >= 0:
        nodes = []
        node = head
        while node is not None:
            nodes.append(node)
            node = node.next
        nodes[-1].next = nodes[pos]
    return head


def build_linked_lists(lists: list, ListNode: type) -> list:
    return [build_linked_list(values, ListNode) for values in lists]


def linked_lists_to_list(heads: list) -> list:
    return [linked_list_to_list(h) for h in heads]


def linked_lists_nodes(heads: list) -> Iterator[Any]:
    for h in heads:
        yield from list_nodes(h)


# --- random-pointer lists -------------------------------------------------------------

def build_random_list(spec: list, Node: type) -> Any:
    nodes = [Node(val) for val, _ in spec]
    for i, (_, random) in enumerate(spec):
        if i + 1 < len(nodes):
            nodes[i].next = nodes[i + 1]
        nodes[i].random = nodes[random] if random is not None else None
    return nodes[0] if nodes else None


def random_list_nodes(head: Any) -> Iterator[Any]:
    """The list's nodes, and any node a random pointer reaches outside it."""
    nodes = list(list_nodes(head))
    yield from nodes
    for n in nodes:
        random = getattr(n, "random", None)
        if random is not None:
            yield random


def random_list_to_list(head: Any) -> list:
    nodes = list(list_nodes(head))
    index = {id(n): i for i, n in enumerate(nodes)}
    out = []
    for n in nodes:
        random = getattr(n, "random", None)
        if random is not None and id(random) not in index:
            raise ValueError("a random pointer leads outside the returned list")
        out.append([n.val, None if random is None else index[id(random)]])
    return out


# --- graphs ---------------------------------------------------------------------------

def build_graph(adjacency: list, Node: type) -> Any:
    if not adjacency:
        return None
    nodes = [Node(i + 1) for i in range(len(adjacency))]
    for i, neighbours in enumerate(adjacency):
        nodes[i].neighbors = [nodes[j - 1] for j in neighbours]
    return nodes[0]


def graph_nodes(start: Any) -> Iterator[Any]:
    if start is None:
        return
    seen = {id(start)}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        yield node
        for nb in node.neighbors:
            if id(nb) not in seen:
                if len(seen) > MAX_NODES:
                    raise StructureCycle("graph")
                seen.add(id(nb))
                queue.append(nb)


def graph_to_list(start: Any) -> list:
    """Adjacency by val, node 1 first. Vals must be 1..n with no repeats."""
    nodes = sorted(graph_nodes(start), key=lambda n: n.val)
    if [n.val for n in nodes] != list(range(1, len(nodes) + 1)):
        raise ValueError("the graph's values are not 1..n")
    return [[nb.val for nb in n.neighbors] for n in nodes]


# --- intervals ------------------------------------------------------------------------

def build_intervals(pairs: list, Interval: type) -> list:
    return [Interval(start, end) for start, end in pairs]


def intervals_to_list(intervals: list) -> list:
    return [[i.start, i.end] for i in intervals]


# --- quad trees -----------------------------------------------------------------------

QUAD_CHILDREN = ("topLeft", "topRight", "bottomLeft", "bottomRight")


def quad_tree_nodes(root: Any) -> Iterator[Any]:
    queue, seen = deque([root] if root is not None else []), 0
    while queue:
        node = queue.popleft()
        seen += 1
        if seen > MAX_NODES:
            raise StructureCycle("quad tree")
        yield node
        if not node.isLeaf:
            children = [getattr(node, c) for c in QUAD_CHILDREN]
            if any(c is None for c in children):
                raise ValueError("a node that isn't a leaf needs four children")
            queue.extend(children)


def quad_tree_to_list(root: Any) -> list:
    return [[1, int(bool(n.val))] if n.isLeaf else [0, None] for n in quad_tree_nodes(root)]


# --- mountain arrays ------------------------------------------------------------------

def build_mountain_array(values: list, MountainArray: type) -> Any:
    return MountainArray(values)


# --- the kinds ------------------------------------------------------------------------

class Kind(NamedTuple):
    class_key: str            # entry in base_setup.CLASSES the problem needs
    class_name: str           # the name that class has in the namespace
    build: Callable | None    # JSON -> objects (None: not usable as an argument)
    back: Callable | None     # objects -> JSON (None: not usable as a return)
    nodes: Callable | None = None  # every node object, for the fresh-copy check


KINDS = {
    "tree": Kind("TreeNode", "TreeNode", build_tree, tree_to_list, tree_nodes),
    "linked_list": Kind("ListNode", "ListNode", build_linked_list, linked_list_to_list, list_nodes),
    "linked_list_cycle": Kind("ListNode", "ListNode", build_cycle_list, None),
    "linked_lists": Kind("ListNode", "ListNode", build_linked_lists, linked_lists_to_list, linked_lists_nodes),
    "random_list": Kind("RandomNode", "Node", build_random_list, random_list_to_list, random_list_nodes),
    "graph": Kind("GraphNode", "Node", build_graph, graph_to_list, graph_nodes),
    "intervals": Kind("Interval", "Interval", build_intervals, intervals_to_list),
    "node_in_tree": Kind("TreeNode", "TreeNode", None, None),   # resolved by child.py
    "node_val": Kind("TreeNode", "TreeNode", None, node_val),
    "quad_tree": Kind("QuadNode", "Node", None, quad_tree_to_list, quad_tree_nodes),
    "mountain_array": Kind("MountainArray", "MountainArray", build_mountain_array, None),
}
ARG_KINDS = {k for k, v in KINDS.items() if v.build is not None} | {"node_in_tree"}
RETURN_KINDS = {k for k, v in KINDS.items() if v.back is not None}
