class CountSquares:

    def __init__(self):
        self.points = Counter()

    def add(self, point: List[int]) -> None:
        self.points[tuple(point)] += 1

    def count(self, point: List[int]) -> int:
        px, py = point
        total = 0
        for (x, y), n in list(self.points.items()):
            if abs(px - x) != abs(py - y) or x == px:
                continue
            total += n * self.points[(x, py)] * self.points[(px, y)]
        return total
