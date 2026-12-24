class Solution:
    def permuteUnique(self, nums: List[int]) -> List[List[int]]:
        counts, res, path = Counter(nums), [], []
        def go():
            if len(path) == len(nums):
                res.append(path[:])
                return
            for x in counts:
                if counts[x]:
                    counts[x] -= 1
                    path.append(x)
                    go()
                    path.pop()
                    counts[x] += 1
        go()
        return res
