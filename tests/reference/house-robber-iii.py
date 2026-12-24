class Solution:
    def rob(self, root: Optional[TreeNode]) -> int:
        def go(node):
            if not node:
                return 0, 0          # (robbing this node, skipping it)
            l, r = go(node.left), go(node.right)
            return node.val + l[1] + r[1], max(l) + max(r)
        return max(go(root))
