import sys
from PyQt5.QtWidgets import QApplication
app = QApplication(sys.argv)

from graphics_items import InputNode, OutputNode, SumNode, BlockNode, BranchNode, ConnectionWire
from sfg_converter import SFGConverter

class MockCanvas:
    def __init__(self):
        self.nodes = []
        self.connections = []

canvas = MockCanvas()

r = InputNode("R")
s = SumNode("Sum")
s.port_signs["bottom"] = "-"
g2 = BlockNode("G2")
g4 = BlockNode("G4")
c = OutputNode("C")

canvas.nodes = [r, s, g2, g4, c]

# R -> Sum(left)
w1 = ConnectionWire(r.out_ports[0], s.in_ports[0])
r.out_ports[0].connections.append(w1)
s.in_ports[0].connections.append(w1)

# Sum(right) -> G2(left)
w2 = ConnectionWire(s.out_ports[0], g2.in_ports[0])
s.out_ports[0].connections.append(w2)
g2.in_ports[0].connections.append(w2)

# G2(right) -> C(left)
w3 = ConnectionWire(g2.out_ports[0], c.in_ports[0])
g2.out_ports[0].connections.append(w3)
c.in_ports[0].connections.append(w3)

# G2(right) -> G4(right) [User's right-to-right connection]
w4 = ConnectionWire(g2.out_ports[0], g4.out_ports[0])
g2.out_ports[0].connections.append(w4)
g4.out_ports[0].connections.append(w4)

# G4(left) -> Sum(bottom)
w5 = ConnectionWire(g4.in_ports[0], s.in_ports[1])
g4.in_ports[0].connections.append(w5)
s.in_ports[1].connections.append(w5)

canvas.connections = [w1, w2, w3, w4, w5]

sfg, ins, outs = SFGConverter.convert(canvas)
print("Nodes:", sfg.nodes)
print("Branches:")
for (u, v), g in sfg.branches.items():
    print(f"  {u} -> {v} : {g}")

from mason_solver import MasonSolver
solver = MasonSolver(sfg, "R", "C")
T = solver.compute_transfer_function()
print("T(s) =", T)
