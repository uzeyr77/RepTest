class Solution:
    def findMinHeightTrees(self, n: int, edges: List[List[int]]) -> List[int]:
        if n == 1:
            return [0]
        adj = defaultdict(set)
        for a, b in edges:
            adj[a].add(b)
            adj[b].add(a)
        leaves = [v for v in range(n) if len(adj[v]) == 1]
        left = n
        while left > 2:
            left -= len(leaves)
            nxt = []
            for leaf in leaves:
                other = adj[leaf].pop()
                adj[other].remove(leaf)
                if len(adj[other]) == 1:
                    nxt.append(other)
            leaves = nxt
        return leaves
