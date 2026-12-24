class Solution:
    def stoneGameII(self, piles: List[int]) -> int:
        n = len(piles)
        suffix = [0] * (n + 1)
        for i in range(n - 1, -1, -1):
            suffix[i] = suffix[i + 1] + piles[i]
        memo = {}
        def best(i, m):    # most stones the player to move gets from piles[i:]
            if i >= n:
                return 0
            if i + 2 * m >= n:
                return suffix[i]
            if (i, m) in memo:
                return memo[(i, m)]
            res = 0
            for x in range(1, 2 * m + 1):
                res = max(res, suffix[i] - best(i + x, max(m, x)))
            memo[(i, m)] = res
            return res
        return best(0, 1)
