class Solution:
    def combinationSum(self, nums: List[int], target: int) -> List[List[int]]:
        res = []
        def go(i, left, path):
            if left == 0:
                res.append(path[:])
                return
            if i == len(nums) or left < 0:
                return
            path.append(nums[i])
            go(i, left - nums[i], path)
            path.pop()
            go(i + 1, left, path)
        go(0, target, [])
        return res
