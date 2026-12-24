class Solution:
    def carPooling(self, trips: List[List[int]], capacity: int) -> bool:
        change = defaultdict(int)
        for count, start, end in trips:
            change[start] += count
            change[end] -= count
        load = 0
        for place in sorted(change):
            load += change[place]
            if load > capacity:
                return False
        return True
