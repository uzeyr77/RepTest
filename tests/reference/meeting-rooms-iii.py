class Solution:
    def mostBooked(self, n: int, meetings: List[List[int]]) -> int:
        free = list(range(n))
        busy = []          # (free at, room)
        count = [0] * n
        for start, end in sorted(meetings):
            while busy and busy[0][0] <= start:
                _, room = heapq.heappop(busy)
                heapq.heappush(free, room)
            if free:
                room = heapq.heappop(free)
                heapq.heappush(busy, (end, room))
            else:
                at, room = heapq.heappop(busy)
                heapq.heappush(busy, (at + end - start, room))
            count[room] += 1
        return count.index(max(count))
