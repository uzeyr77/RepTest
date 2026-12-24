class Solution:
    def minPathSum(self, grid: List[List[int]]) -> int:
        rows, cols = len(grid), len(grid[0])
        dp = [float("inf")] * cols
        dp[0] = 0
        for r in range(rows):
            for c in range(cols):
                left = dp[c - 1] if c else float("inf")
                dp[c] = grid[r][c] + min(dp[c], left)
        return dp[-1]
