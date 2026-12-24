class Solution:
    def calcEquation(self, equations: List[List[str]], values: List[float], queries: List[List[str]]) -> List[float]:
        graph = defaultdict(list)
        for (a, b), v in zip(equations, values):
            graph[a].append((b, v))
            graph[b].append((a, 1 / v))
        def ask(src, dst):
            if src not in graph or dst not in graph:
                return -1.0
            seen, queue = {src}, deque([(src, 1.0)])
            while queue:
                node, product = queue.popleft()
                if node == dst:
                    return product
                for nxt, v in graph[node]:
                    if nxt not in seen:
                        seen.add(nxt)
                        queue.append((nxt, product * v))
            return -1.0
        return [ask(a, b) for a, b in queries]
