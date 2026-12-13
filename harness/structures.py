"""Turn test-case JSON into trees and linked lists, and back.

Trees use LeetCode's level-order form: [1, null, 2, 3]. Linked lists are plain
lists of values: [1, 2, 3]. Nodes are made from the class in the submission's own
namespace, so `isinstance` checks and node construction in the submission work.
"""

from collections import deque
from typing import Any

MAX_NODES = 100_000  # stops a cycle in a returned list or tree from hanging the harness


class StructureCycle(Exception):
    """A returned list or tree has a cycle, or is impossibly large."""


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


def build_linked_list(values: list | None, ListNode: type) -> Any:
    head = None
    for v in reversed(values or []):
        node = ListNode(v)
        node.next = head
        head = node
    return head


def linked_list_to_list(head: Any) -> list:
    out = []
    while head is not None:
        if len(out) > MAX_NODES:
            raise StructureCycle("linked list")
        out.append(head.val)
        head = head.next
    return out


# type name in a test file -> (class it needs, build from JSON, turn back into JSON)
KINDS = {
    "tree": ("TreeNode", build_tree, tree_to_list),
    "linked_list": ("ListNode", build_linked_list, linked_list_to_list),
}
