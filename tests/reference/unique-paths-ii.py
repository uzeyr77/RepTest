class Solution:
    def uniquePathsWithObstacles(self, obstacleGrid: List[List[int]]) -> int:
        cols = len(obstacleGrid[0])
        dp = [0] * cols
        dp[0] = 1
        for row in obstacleGrid:
            for c in range(cols):
                if row[c]:
                    dp[c] = 0
                elif c:
                    dp[c] += dp[c - 1]
        return dp[-1]
