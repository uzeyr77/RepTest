class Solution:
    def numSquares(self, n: int) -> int:
        dp = [0] + [n] * n
        for t in range(1, n + 1):
            s = 1
            while s * s <= t:
                dp[t] = min(dp[t], dp[t - s * s] + 1)
                s += 1
        return dp[n]
