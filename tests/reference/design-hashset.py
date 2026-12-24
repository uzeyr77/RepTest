class MyHashSet:

    def __init__(self):
        self.buckets = [[] for _ in range(1009)]

    def add(self, key: int) -> None:
        b = self.buckets[key % 1009]
        if key not in b:
            b.append(key)

    def remove(self, key: int) -> None:
        b = self.buckets[key % 1009]
        if key in b:
            b.remove(key)

    def contains(self, key: int) -> bool:
        return key in self.buckets[key % 1009]
