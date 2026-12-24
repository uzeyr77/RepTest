class Solution:
    def canPartitionKSubsets(self, nums: List[int], k: int) -> bool:
        total = sum(nums)
        if total % k:
            return False
        target = total // k
        nums = sorted(nums, reverse=True)
        if nums[0] > target:
            return False
        buckets = [0] * k
        def go(i):
            if i == len(nums):
                return True
            for j in range(k):
                if buckets[j] + nums[i] <= target:
                    buckets[j] += nums[i]
                    if go(i + 1):
                        return True
                    buckets[j] -= nums[i]
                if buckets[j] == 0:
                    break
            return False
        return go(0)
