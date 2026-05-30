import sympy as sp
from typing import List, Tuple, Dict

class SFGModel:
    def __init__(self):
        self.nodes = []
        self.branches = {}
    def add_node(self, node):
        if node not in self.nodes:
            self.nodes.append(node)
    def add_branch(self, source, target, gain):
        self.add_node(source)
        self.add_node(target)
        parsed = sp.sympify(gain)
        edge = (source, target)
        if edge in self.branches:
            self.branches[edge] = self.branches[edge] + parsed
        else:
            self.branches[edge] = parsed
    def get_successors(self, node):
        return [v for (u, v) in self.branches if u == node]
    def get_predecessors(self, node):
        return [u for (u, v) in self.branches if v == node]
    def clear(self):
        self.nodes.clear()
        self.branches.clear()
