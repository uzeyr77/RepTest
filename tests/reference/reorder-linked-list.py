class Solution:
    def reorderList(self, head: Optional[ListNode]) -> None:
        if not head or not head.next:
            return
        slow, fast = head, head.next
        while fast and fast.next:
            slow, fast = slow.next, fast.next.next
        second, slow.next = slow.next, None
        prev = None
        while second:
            second.next, prev, second = prev, second, second.next
        first = head
        while prev:
            nxt1, nxt2 = first.next, prev.next
            first.next, prev.next = prev, nxt1
            first, prev = nxt1, nxt2
