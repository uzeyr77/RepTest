class MyHashMap:

    def __init__(self):
        self.buckets = [[] for _ in range(1009)]

    def put(self, key: int, value: int) -> None:
        b = self.buckets[key % 1009]
        for pair in b:
            if pair[0] == key:
                pair[1] = value
                return
        b.append([key, value])

    def get(self, key: int) -> int:
        for k, v in self.buckets[key % 1009]:
            if k == key:
                return v
        return -1

    def remove(self, key: int) -> None:
        b = self.buckets[key % 1009]
        self.buckets[key % 1009] = [p for p in b if p[0] != key]
