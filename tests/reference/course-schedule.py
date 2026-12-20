class Solution:
    def canFinish(self, numCourses: int, prerequisites: List[List[int]]) -> bool:
        after = defaultdict(list)
        need = [0] * numCourses
        for course, pre in prerequisites:
            after[pre].append(course)
            need[course] += 1
        queue = deque(i for i in range(numCourses) if need[i] == 0)
        done = 0
        while queue:
            c = queue.popleft()
            done += 1
            for nxt in after[c]:
                need[nxt] -= 1
                if need[nxt] == 0:
                    queue.append(nxt)
        return done == numCourses
