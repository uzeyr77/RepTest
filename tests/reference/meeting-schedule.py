class Solution:
    def canAttendMeetings(self, intervals: List[Interval]) -> bool:
        intervals = sorted(intervals, key=lambda i: i.start)
        return all(a.end <= b.start for a, b in zip(intervals, intervals[1:]))
