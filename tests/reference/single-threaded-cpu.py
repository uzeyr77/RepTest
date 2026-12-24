class Solution:
    def getOrder(self, tasks: List[List[int]]) -> List[int]:
        order = sorted(range(len(tasks)), key=lambda i: tasks[i][0])
        heap, res, time, i = [], [], 0, 0
        while len(res) < len(tasks):
            if not heap and time < tasks[order[i]][0]:
                time = tasks[order[i]][0]
            while i < len(order) and tasks[order[i]][0] <= time:
                j = order[i]
                heapq.heappush(heap, (tasks[j][1], j))
                i += 1
            length, j = heapq.heappop(heap)
            time += length
            res.append(j)
        return res
