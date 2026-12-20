class Solution:
    def generateParenthesis(self, n: int) -> List[str]:
        res = []
        def go(s, opened, closed):
            if len(s) == 2 * n:
                res.append(s)
                return
            if opened < n:
                go(s + "(", opened + 1, closed)
            if closed < opened:
                go(s + ")", opened, closed + 1)
        go("", 0, 0)
        return res
