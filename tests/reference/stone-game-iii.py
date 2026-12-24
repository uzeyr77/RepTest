class Solution:
    def stoneGameIII(self, stoneValue: List[int]) -> str:
        n = len(stoneValue)
        dp = [0] * (n + 1)      # best lead the player to move can get from i
        for i in range(n - 1, -1, -1):
            dp[i] = float("-inf")
            taken = 0
            for j in range(i, min(i + 3, n)):
                taken += stoneValue[j]
                dp[i] = max(dp[i], taken - dp[j + 1])
        return "Alice" if dp[0] > 0 else "Bob" if dp[0] < 0 else "Tie"
