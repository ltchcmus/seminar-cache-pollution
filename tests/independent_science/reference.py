# Adapted from Thinh (oppaii230205) independent RC1 review; original retained under reviews/thinh.
"""Serial oracle with explicit membership and byte accounting. No RC imports."""
from collections import OrderedDict


class Reference:
    def __init__(self, policy, budget):
        self.policy = policy
        self.ghost_limit = budget // 10 if policy == 'lru_twohit' else 0
        self.limit = budget - self.ghost_limit
        self.resident = OrderedDict()
        self.ghost = OrderedDict()
        self.used = self.markers = self.evictions = self.ghost_evictions = 0

    def request(self, key, size):
        if key in self.resident:
            self.resident[key][1] += 1
            self.resident.move_to_end(key)
            return True
        cost = size + len(key.encode('utf8')) + 64
        marker = len(key.encode('utf8')) + 32
        if cost > self.limit:
            return False
        if self.policy == 'lru_twohit':
            if key not in self.ghost:
                if marker <= self.ghost_limit:
                    while self.markers + marker > self.ghost_limit:
                        _, old = self.ghost.popitem(last=False)
                        self.markers -= old
                        self.ghost_evictions += 1
                    self.ghost[key] = marker
                    self.markers += marker
                return False
            self.markers -= self.ghost.pop(key)
        while self.used + cost > self.limit:
            victim = min(self.resident, key=lambda k: self.resident[k][1]) if self.policy == 'lfu_all' else next(iter(self.resident))
            self.used -= self.resident.pop(victim)[0]
            self.evictions += 1
        self.resident[key] = [cost, 1]
        self.used += cost
        return False
