class Solution:
    def maxSubarraySumCircular(self, nums: List[int]) -> int:
        best_max = best_min = cur_max = cur_min = nums[0]
        for x in nums[1:]:
            cur_max = max(x, cur_max + x)
            cur_min = min(x, cur_min + x)
            best_max = max(best_max, cur_max)
            best_min = min(best_min, cur_min)
        total = sum(nums)
        return best_max if best_max < 0 else max(best_max, total - best_min)
