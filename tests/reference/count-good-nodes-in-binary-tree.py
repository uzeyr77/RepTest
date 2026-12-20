class Solution:
    def goodNodes(self, root: TreeNode) -> int:
        def walk(node, top):
            if not node:
                return 0
            good = node.val >= top
            top = max(top, node.val)
            return good + walk(node.left, top) + walk(node.right, top)
        return walk(root, float("-inf"))
