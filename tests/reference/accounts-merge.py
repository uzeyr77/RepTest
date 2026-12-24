class Solution:
    def accountsMerge(self, accounts: List[List[str]]) -> List[List[str]]:
        parent = list(range(len(accounts)))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        owner = {}
        for i, account in enumerate(accounts):
            for email in account[1:]:
                if email in owner:
                    parent[find(i)] = find(owner[email])
                else:
                    owner[email] = i
        groups = defaultdict(set)
        for email, i in owner.items():
            groups[find(i)].add(email)
        return [[accounts[i][0]] + sorted(emails) for i, emails in groups.items()]
