class Solution:
    def combine(self, n: int, k: int) -> List[List[int]]:
        res, path = [], []
        def go(start):
            if len(path) == k:
                res.append(path[:])
                return
            for x in range(start, n + 1):
                path.append(x)
                go(x + 1)
                path.pop()
        go(1)
        return res
