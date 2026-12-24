class Solution:
    def shipWithinDays(self, weights: List[int], days: int) -> int:
        def days_needed(cap):
            d, load = 1, 0
            for w in weights:
                if load + w > cap:
                    d, load = d + 1, 0
                load += w
            return d
        l, r = max(weights), sum(weights)
        while l < r:
            m = (l + r) // 2
            if days_needed(m) <= days:
                r = m
            else:
                l = m + 1
        return l
