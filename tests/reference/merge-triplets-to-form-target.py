class Solution:
    def mergeTriplets(self, triplets: List[List[int]], target: List[int]) -> bool:
        have = [False] * 3
        for t in triplets:
            if all(t[i] <= target[i] for i in range(3)):
                for i in range(3):
                    if t[i] == target[i]:
                        have[i] = True
        return all(have)
