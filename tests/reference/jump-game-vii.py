class Solution:
    def canReach(self, s: str, minJump: int, maxJump: int) -> bool:
        n = len(s)
        reach = [False] * n
        reach[0] = True
        window = 0     # reachable indexes in [i - maxJump, i - minJump]
        for i in range(1, n):
            if i - minJump >= 0 and reach[i - minJump]:
                window += 1
            if i - maxJump - 1 >= 0 and reach[i - maxJump - 1]:
                window -= 1
            reach[i] = window > 0 and s[i] == "0"
        return reach[-1]
