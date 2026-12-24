class Solution:
    def openLock(self, deadends: List[str], target: str) -> int:
        dead = set(deadends)
        if "0000" in dead:
            return -1
        seen, queue = {"0000"}, deque([("0000", 0)])
        while queue:
            code, turns = queue.popleft()
            if code == target:
                return turns
            for i in range(4):
                d = int(code[i])
                for step in (1, -1):
                    nxt = code[:i] + str((d + step) % 10) + code[i + 1:]
                    if nxt not in seen and nxt not in dead:
                        seen.add(nxt)
                        queue.append((nxt, turns + 1))
        return -1
