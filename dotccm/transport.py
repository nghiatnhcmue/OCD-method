from __future__ import annotations

import heapq

import numpy as np
import ot


# chi phí nền: Dijkstra dừng ở độ sâu r; gọi như hàm để có W_eta giữa hai hồ sơ
class GroundCost:
    def __init__(self, profiles, radius_hops, eta_factor):
        self.adjacency = profiles.adjacency
        self._cost = {}
        max_cost = 0.0
        for source in profiles.nodes:
            reached = self._truncated_dijkstra(source, radius_hops)
            self._cost[source] = reached
            if reached:
                max_cost = max(max_cost, max(reached.values()))
        self.c_max = 1.25 * max_cost if max_cost > 0 else 1.0
        costs = [c for row in self._cost.values() for c in row.values() if c > 0]
        self.eta = eta_factor * float(np.median(costs)) if costs else 0.05

    def _truncated_dijkstra(self, source, radius_hops):
        best = {source: (0.0, 0)}
        heap = [(0.0, 0, str(source), source)]
        while heap:
            dist, hops, _, node = heapq.heappop(heap)
            if (dist, hops) != best.get(node, (None, None)):
                continue
            if hops >= radius_hops:
                continue
            for nbr, w in self.adjacency[node]:
                nd = dist + 1.0 / w
                nh = hops + 1
                if nbr not in best or nd < best[nbr][0]:
                    best[nbr] = (nd, nh)
                    heapq.heappush(heap, (nd, nh, str(nbr), nbr))
        return {node: d for node, (d, _) in best.items()}

    def cost(self, i, j):
        if i == j:
            return 0.0
        return self._cost.get(i, {}).get(j, self.c_max)

    def __call__(self, sig_a, sig_b):
        keys_a = sorted(sig_a, key=str)
        keys_b = sorted(sig_b, key=str)
        a = np.array([sig_a[k] for k in keys_a], dtype=np.float64)
        b = np.array([sig_b[k] for k in keys_b], dtype=np.float64)
        a /= a.sum()
        b /= b.sum()
        cost = np.array([[self.cost(i, j) for j in keys_b] for i in keys_a], dtype=np.float64)
        if min(len(keys_a), len(keys_b)) < 10:
            return float(ot.emd2(a, b, cost))
        value = float(ot.sinkhorn2(a, b, cost, reg=self.eta, numItermax=200))
        if not np.isfinite(value):
            value = float(ot.emd2(a, b, cost))
        return value
