class Solution:
    def isNStraightHand(self, hand: List[int], groupSize: int) -> bool:
        if len(hand) % groupSize:
            return False
        count = Counter(hand)
        for start in sorted(count):
            n = count[start]
            if n:
                for v in range(start, start + groupSize):
                    if count[v] < n:
                        return False
                    count[v] -= n
        return True
