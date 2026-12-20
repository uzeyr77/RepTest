class Solution:
    def characterReplacement(self, s: str, k: int) -> int:
        count = defaultdict(int)
        l = top = best = 0
        for r, c in enumerate(s):
            count[c] += 1
            top = max(top, count[c])
            while (r - l + 1) - top > k:
                count[s[l]] -= 1
                l += 1
            best = max(best, r - l + 1)
        return best
