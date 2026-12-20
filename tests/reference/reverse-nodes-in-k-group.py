class Solution:
    def reverseKGroup(self, head: Optional[ListNode], k: int) -> Optional[ListNode]:
        dummy = ListNode(0, head)
        before = dummy
        while True:
            kth = before
            for _ in range(k):
                kth = kth.next
                if not kth:
                    return dummy.next
            after = kth.next
            prev, cur = after, before.next
            while cur is not after:
                cur.next, prev, cur = prev, cur, cur.next
            first = before.next
            before.next = kth
            before = first
