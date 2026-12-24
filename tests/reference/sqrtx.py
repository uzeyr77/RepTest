class Solution:
    def mySqrt(self, x: int) -> int:
        l, r, res = 0, x, 0
        while l <= r:
            m = (l + r) // 2
            if m * m <= x:
                res, l = m, m + 1
            else:
                r = m - 1
        return res
