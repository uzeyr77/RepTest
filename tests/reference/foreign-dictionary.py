class Solution:
    def foreignDictionary(self, words: List[str]) -> str:
        letters = {c for w in words for c in w}
        after = {c: set() for c in letters}
        for a, b in zip(words, words[1:]):
            for x, y in zip(a, b):
                if x != y:
                    after[x].add(y)
                    break
            else:
                if len(a) > len(b):
                    return ""
        need = {c: 0 for c in letters}
        for c in letters:
            for d in after[c]:
                need[d] += 1
        queue = deque(sorted(c for c in letters if need[c] == 0))
        out = []
        while queue:
            c = queue.popleft()
            out.append(c)
            for d in sorted(after[c]):
                need[d] -= 1
                if need[d] == 0:
                    queue.append(d)
        return "".join(out) if len(out) == len(letters) else ""
