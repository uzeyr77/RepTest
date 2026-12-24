class Solution:
    def lastStoneWeightII(self, stones: List[int]) -> int:
        total = sum(stones)
        reachable = {0}
        for s in stones:
            reachable |= {r + s for r in reachable}
        return min(abs(total - 2 * r) for r in reachable)
