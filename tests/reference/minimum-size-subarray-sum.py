class Solution:
    def minSubArrayLen(self, target: int, nums: List[int]) -> int:
        best, total, l = float("inf"), 0, 0
        for r, x in enumerate(nums):
            total += x
            while total >= target:
                best = min(best, r - l + 1)
                total -= nums[l]
                l += 1
        return 0 if best == float("inf") else best
