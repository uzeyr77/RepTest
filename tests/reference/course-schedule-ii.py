class Solution:
    def findOrder(self, numCourses: int, prerequisites: List[List[int]]) -> List[int]:
        after = defaultdict(list)
        need = [0] * numCourses
        for course, pre in prerequisites:
            after[pre].append(course)
            need[course] += 1
        queue = deque(i for i in range(numCourses) if need[i] == 0)
        order = []
        while queue:
            c = queue.popleft()
            order.append(c)
            for nxt in after[c]:
                need[nxt] -= 1
                if need[nxt] == 0:
                    queue.append(nxt)
        return order if len(order) == numCourses else []
