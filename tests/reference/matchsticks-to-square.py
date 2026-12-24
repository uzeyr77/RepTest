class Solution:
    def makesquare(self, matchsticks: List[int]) -> bool:
        total = sum(matchsticks)
        if total % 4:
            return False
        side = total // 4
        sticks = sorted(matchsticks, reverse=True)
        if sticks[0] > side:
            return False
        sides = [0] * 4
        def go(i):
            if i == len(sticks):
                return True
            for j in range(4):
                if sides[j] + sticks[i] <= side:
                    sides[j] += sticks[i]
                    if go(i + 1):
                        return True
                    sides[j] -= sticks[i]
                if sides[j] == 0:
                    break
            return False
        return go(0)
