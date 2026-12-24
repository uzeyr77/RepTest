class Solution:
    def convertToTitle(self, columnNumber: int) -> str:
        out = []
        while columnNumber:
            columnNumber -= 1
            out.append(chr(ord("A") + columnNumber % 26))
            columnNumber //= 26
        return "".join(reversed(out))
