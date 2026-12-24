class Solution:
    def canTraverseAllPairs(self, nums: List[int]) -> bool:
        n = len(nums)
        if n == 1:
            return True
        parent = list(range(n))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        first = {}
        for i, x in enumerate(nums):
            if x == 1:
                return False
            f = 2
            while f * f <= x:
                if x % f == 0:
                    if f in first:
                        parent[find(i)] = find(first[f])
                    else:
                        first[f] = i
                    while x % f == 0:
                        x //= f
                f += 1
            if x > 1:
                if x in first:
                    parent[find(i)] = find(first[x])
                else:
                    first[x] = i
        root = find(0)
        return all(find(i) == root for i in range(n))
