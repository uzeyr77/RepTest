class Solution:
    def minMeetingRooms(self, intervals: List[Interval]) -> int:
        ends = []
        for i in sorted(intervals, key=lambda i: i.start):
            if ends and ends[0] <= i.start:
                heapq.heapreplace(ends, i.end)
            else:
                heapq.heappush(ends, i.end)
        return len(ends)
