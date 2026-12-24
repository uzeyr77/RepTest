class Solution:
    def majorityElement(self, nums: List[int]) -> List[int]:
        counts = Counter(nums)
        return [x for x, c in counts.items() if c > len(nums) // 3]
