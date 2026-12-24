class Solution:
    def guessNumber(self, n: int) -> int:
        l, r = 1, n
        while True:
            m = (l + r) // 2
            g = guess(m)
            if g == 0:
                return m
            if g < 0:
                r = m - 1
            else:
                l = m + 1
