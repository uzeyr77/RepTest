class Solution:
    def isMatch(self, s: str, p: str) -> bool:
        memo = {}
        def go(i, j):
            if (i, j) in memo:
                return memo[(i, j)]
            if j == len(p):
                return i == len(s)
            first = i < len(s) and p[j] in (s[i], ".")
            if j + 1 < len(p) and p[j + 1] == "*":
                res = go(i, j + 2) or (first and go(i + 1, j))
            else:
                res = first and go(i + 1, j + 1)
            memo[(i, j)] = res
            return res
        return go(0, 0)
