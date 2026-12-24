class Solution:
    def construct(self, grid: List[List[int]]) -> 'Node':
        def build(r, c, n):
            first = grid[r][c]
            if all(grid[i][j] == first for i in range(r, r + n) for j in range(c, c + n)):
                return Node(first == 1, True)
            h = n // 2
            return Node(True, False, build(r, c, h), build(r, c + h, h),
                        build(r + h, c, h), build(r + h, c + h, h))
        return build(0, 0, len(grid))
