class Solution:
    def maxCoins(self, nums: List[int]) -> int:
        vals = [1] + nums + [1]
        n = len(vals)
        dp = [[0] * n for _ in range(n)]
        for gap in range(2, n):
            for l in range(n - gap):
                r = l + gap
                dp[l][r] = max(vals[l] * vals[i] * vals[r] + dp[l][i] + dp[i][r] for i in range(l + 1, r))
        return dp[0][n - 1]
