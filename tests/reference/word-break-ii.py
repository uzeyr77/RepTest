class Solution:
    def wordBreak(self, s: str, wordDict: List[str]) -> List[str]:
        words = set(wordDict)
        memo = {}
        def go(i):
            if i == len(s):
                return [""]
            if i in memo:
                return memo[i]
            out = []
            for j in range(i + 1, len(s) + 1):
                if s[i:j] in words:
                    for rest in go(j):
                        out.append(s[i:j] + (" " + rest if rest else ""))
            memo[i] = out
            return out
        return go(0)
