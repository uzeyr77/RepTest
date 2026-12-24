class Solution:
    def integerBreak(self, n: int) -> int:
        dp = [0, 1] + [0] * (n - 1)
        for t in range(2, n + 1):
            for a in range(1, t):
                dp[t] = max(dp[t], a * (t - a), a * dp[t - a])
        return dp[n]
