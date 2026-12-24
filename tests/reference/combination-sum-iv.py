class Solution:
    def combinationSum4(self, nums: List[int], target: int) -> int:
        dp = [1] + [0] * target
        for t in range(1, target + 1):
            dp[t] = sum(dp[t - x] for x in nums if x <= t)
        return dp[target]
