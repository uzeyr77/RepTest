class Solution:
    def numDecodings(self, s: str) -> int:
        if not s:
            return 0
        prev, cur = 1, 0 if s[0] == "0" else 1
        for i in range(1, len(s)):
            nxt = 0
            if s[i] != "0":
                nxt += cur
            if 10 <= int(s[i - 1:i + 1]) <= 26:
                nxt += prev
            prev, cur = cur, nxt
        return cur
