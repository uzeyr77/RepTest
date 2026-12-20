class Solution:
    def findTargetSumWays(self, nums: List[int], target: int) -> int:
        ways = Counter({0: 1})
        for n in nums:
            nxt = Counter()
            for s, w in ways.items():
                nxt[s + n] += w
                nxt[s - n] += w
            ways = nxt
        return ways[target]
