import sympy as sp
import networkx as nx
from typing import List, Tuple, Dict, Any
from itertools import combinations
from sfg_model import SFGModel

class MasonSolver:
    def __init__(self, sfg):
        self.sfg = sfg
    def _build_nx(self):
        G = nx.DiGraph()
        for node in self.sfg.nodes:
            G.add_node(node)
        for (u, v), gain in self.sfg.branches.items():
            G.add_edge(u, v, gain=gain)
        return G
    def find_forward_paths(self, start, end):
        G = self._build_nx()
        paths = []
        for node_list in nx.all_simple_paths(G, start, end):
            gain = sp.Integer(1)
            for i in range(len(node_list) - 1):
                u, v = node_list[i], node_list[i+1]
                gain *= G[u][v]['gain']
            paths.append((node_list, sp.expand(gain)))
        return paths
    def find_loops(self):
        G = self._build_nx()
        loops = []
        for cycle in nx.simple_cycles(G):
            gain = sp.Integer(1)
            for i in range(len(cycle)):
                u = cycle[i]
                v = cycle[(i+1) % len(cycle)]
                gain *= G[u][v]['gain']
            loops.append((cycle, sp.expand(gain)))
        return loops
    @staticmethod
    def _non_touching(a, b):
        return not bool(set(a) & set(b))
    def find_non_touching_loops(self, loops):
        result = {}
        n = len(loops)
        for size in range(2, n+1):
            group = []
            for idxs in combinations(range(n), size):
                if all(self._non_touching(loops[a][0], loops[b][0]) for a, b in combinations(idxs, 2)):
                    prod = sp.Integer(1)
                    for i in idxs:
                        prod *= loops[i][1]
                    group.append((list(idxs), sp.expand(prod)))
            if not group:
                break
            result[size] = group
        return result
    def _compute_delta(self, loops, nt):
        delta = sp.Integer(1)
        if loops:
            delta -= sum(g for _, g in loops)
        sign = +1
        for size in sorted(nt.keys()):
            delta += sign * sum(g for _, g in nt[size])
            sign *= -1
        return sp.expand(delta)
    def _compute_cofactor(self, path_nodes, loops):
        path_set = set(path_nodes)
        remaining = [(nodes, g) for nodes, g in loops if not (set(nodes) & path_set)]
        nt_k = self.find_non_touching_loops(remaining)
        return self._compute_delta(remaining, nt_k)
    def solve(self, start, end):
        paths  = self.find_forward_paths(start, end)
        loops  = self.find_loops()
        nt     = self.find_non_touching_loops(loops)
        delta  = self._compute_delta(loops, nt)
        delta_s = sp.simplify(delta)
        numerator = sp.Integer(0)
        cofactors = []
        for path_nodes, path_gain in paths:
            dk = self._compute_cofactor(path_nodes, loops)
            dk_s = sp.simplify(dk)
            cofactors.append(dk_s)
            numerator += path_gain * dk_s
        numerator = sp.expand(numerator)
        if delta_s == 0:
            tf = sp.Integer(0)
        else:
            tf = sp.cancel(sp.simplify(numerator / delta_s))
        return {
            "paths": paths, "loops": loops, "non_touching": nt,
            "delta": delta, "delta_simplified": delta_s,
            "cofactors": cofactors, "transfer_function": tf,
        }
