class Solution:
    def minCostConnectPoints(self, points: List[List[int]]) -> int:
        n = len(points)
        best = [float("inf")] * n
        used = [False] * n
        best[0] = 0
        total = 0
        for _ in range(n):
            i = min((j for j in range(n) if not used[j]), key=lambda j: best[j])
            used[i] = True
            total += best[i]
            xi, yi = points[i]
            for j in range(n):
                if not used[j]:
                    best[j] = min(best[j], abs(xi - points[j][0]) + abs(yi - points[j][1]))
        return total
