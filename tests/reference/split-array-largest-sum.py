class Solution:
    def splitArray(self, nums: List[int], k: int) -> int:
        def parts(cap):
            count, total = 1, 0
            for x in nums:
                if total + x > cap:
                    count, total = count + 1, 0
                total += x
            return count
        l, r = max(nums), sum(nums)
        while l < r:
            m = (l + r) // 2
            if parts(m) <= k:
                r = m
            else:
                l = m + 1
        return l
