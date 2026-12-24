class Solution:
    def longestDiverseString(self, a: int, b: int, c: int) -> str:
        heap = [(-n, ch) for n, ch in ((a, "a"), (b, "b"), (c, "c")) if n]
        heapq.heapify(heap)
        res = []
        while heap:
            n, ch = heapq.heappop(heap)
            if len(res) >= 2 and res[-1] == res[-2] == ch:
                if not heap:
                    break
                n2, ch2 = heapq.heappop(heap)
                res.append(ch2)
                if n2 + 1:
                    heapq.heappush(heap, (n2 + 1, ch2))
                heapq.heappush(heap, (n, ch))
            else:
                res.append(ch)
                if n + 1:
                    heapq.heappush(heap, (n + 1, ch))
        return "".join(res)
