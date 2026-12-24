class Solution:
    def buildMatrix(self, k: int, rowConditions: List[List[int]], colConditions: List[List[int]]) -> List[List[int]]:
        def order(conditions):
            adj = defaultdict(list)
            indegree = [0] * (k + 1)
            for a, b in conditions:
                adj[a].append(b)
                indegree[b] += 1
            queue = deque(v for v in range(1, k + 1) if indegree[v] == 0)
            out = []
            while queue:
                v = queue.popleft()
                out.append(v)
                for w in adj[v]:
                    indegree[w] -= 1
                    if indegree[w] == 0:
                        queue.append(w)
            return out if len(out) == k else None
        rows, cols = order(rowConditions), order(colConditions)
        if rows is None or cols is None:
            return []
        col_of = {v: i for i, v in enumerate(cols)}
        grid = [[0] * k for _ in range(k)]
        for r, v in enumerate(rows):
            grid[r][col_of[v]] = v
        return grid
