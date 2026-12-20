class Solution:
    def eraseOverlapIntervals(self, intervals: List[List[int]]) -> int:
        removed, end = 0, float("-inf")
        for a, b in sorted(intervals, key=lambda x: x[1]):
            if a >= end:
                end = b
            else:
                removed += 1
        return removed
