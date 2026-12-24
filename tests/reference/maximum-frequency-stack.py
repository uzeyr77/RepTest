class FreqStack:

    def __init__(self):
        self.count = defaultdict(int)
        self.groups = defaultdict(list)
        self.top = 0

    def push(self, val: int) -> None:
        self.count[val] += 1
        f = self.count[val]
        self.groups[f].append(val)
        self.top = max(self.top, f)

    def pop(self) -> int:
        val = self.groups[self.top].pop()
        self.count[val] -= 1
        if not self.groups[self.top]:
            self.top -= 1
        return val
