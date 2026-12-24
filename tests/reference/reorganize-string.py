class Solution:
    def reorganizeString(self, s: str) -> str:
        heap = [(-c, ch) for ch, c in Counter(s).items()]
        heapq.heapify(heap)
        res, held = [], None
        while heap:
            c, ch = heapq.heappop(heap)
            res.append(ch)
            if held:
                heapq.heappush(heap, held)
                held = None
            if c + 1 < 0:
                held = (c + 1, ch)
        return "".join(res) if not held else ""
