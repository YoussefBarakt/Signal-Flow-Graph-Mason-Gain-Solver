import pytest
import sympy as sp
from sfg_model import SFGModel
from mason_solver import MasonSolver

def test_add_node_and_branch():
    sfg = SFGModel()
    sfg.add_branch('x1', 'x2', 'G1')
    assert 'x1' in sfg.nodes
    assert 'x2' in sfg.nodes
    assert ('x1', 'x2') in sfg.branches
    assert sfg.branches[('x1', 'x2')] == sp.sympify('G1')

def test_parallel_branches():
    sfg = SFGModel()
    sfg.add_branch('x1', 'x2', 'G1')
    sfg.add_branch('x1', 'x2', 'G2')
    # Parallel branches should sum
    expected = sp.sympify('G1 + G2')
    assert sfg.branches[('x1', 'x2')] == expected

def test_find_forward_paths():
    sfg = SFGModel()
    sfg.add_branch('x1', 'x2', 'G1')
    sfg.add_branch('x2', 'x3', 'G2')
    sfg.add_branch('x1', 'x3', 'G3') # parallel path
    solver = MasonSolver(sfg)
    paths = solver.find_forward_paths('x1', 'x3')
    assert len(paths) == 2
    # P1: x1 -> x2 -> x3, Gain: G1*G2
    # P2: x1 -> x3, Gain: G3
    gains = [p[1] for p in paths]
    assert sp.sympify('G1*G2') in gains
    assert sp.sympify('G3') in gains

def test_find_loops():
    sfg = SFGModel()
    sfg.add_branch('x1', 'x2', 'G1')
    sfg.add_branch('x2', 'x1', '-H1')
    sfg.add_branch('x2', 'x3', 'G2')
    sfg.add_branch('x3', 'x3', '-H2') # self loop
    solver = MasonSolver(sfg)
    loops = solver.find_loops()
    assert len(loops) == 2
    gains = [l[1] for l in loops]
    assert sp.sympify('-G1*H1') in gains
    assert sp.sympify('-H2') in gains

def test_non_touching_loops():
    sfg = SFGModel()
    # Loop 1: x1 <-> x2
    sfg.add_branch('x1', 'x2', 'G1')
    sfg.add_branch('x2', 'x1', 'H1')
    # Loop 2: x3 <-> x4
    sfg.add_branch('x3', 'x4', 'G2')
    sfg.add_branch('x4', 'x3', 'H2')
    solver = MasonSolver(sfg)
    loops = solver.find_loops()
    nt = solver.find_non_touching_loops(loops)
    assert 2 in nt
    assert len(nt[2]) == 1 # one pair of non-touching loops
    expected_product = sp.sympify('G1*H1*G2*H2')
    assert nt[2][0][1] == expected_product

def test_disconnected_graph():
    sfg = SFGModel()
    sfg.add_node('x1')
    sfg.add_node('x2')
    solver = MasonSolver(sfg)
    res = solver.solve('x1', 'x2')
    assert res['transfer_function'] == 0

def test_single_node():
    sfg = SFGModel()
    sfg.add_node('x1')
    solver = MasonSolver(sfg)
    # Start and end at same node, no branches
    res = solver.solve('x1', 'x1')
    # Technically, path gain is 1, Delta is 1
    assert res['transfer_function'] == 1

# --- Example 1: Simple feedback system ---
def test_example_1():
    sfg = SFGModel()
    # Forward: G1 * G2
    # Feedback: H1
    # Nodes: IN -> e -> v -> OUT
    sfg.add_branch('IN', 'e', '1')
    sfg.add_branch('e', 'v', 'G1')
    sfg.add_branch('v', 'OUT', 'G2')
    sfg.add_branch('OUT', 'e', '-H1') # negative feedback
    
    solver = MasonSolver(sfg)
    res = solver.solve('IN', 'OUT')
    
    # Expected T(s) = G1*G2 / (1 + G1*G2*H1)
    expected = sp.sympify('(G1*G2) / (1 + G1*G2*H1)')
    assert sp.simplify(res['transfer_function'] - expected) == 0

# --- Example 2: Prompt-specified structure ---
def test_example_2():
    sfg = SFGModel()
    # Nodes: x0 -> x1 -> x2 -> x3 -> x4
    # Branches: x0->x1(G1), x1->x2(G2), x2->x3(G3), x3->x4(1)
    sfg.add_branch('x0', 'x1', 'G1')
    sfg.add_branch('x1', 'x2', 'G2')
    sfg.add_branch('x2', 'x3', 'G3')
    sfg.add_branch('x3', 'x4', '1')
    
    # Loops: x2->x3->x2 (-H1), x1->x2->x3->x1 (-H2)
    sfg.add_branch('x3', 'x2', '-H1')
    sfg.add_branch('x3', 'x1', '-H2')
    
    solver = MasonSolver(sfg)
    res = solver.solve('x0', 'x4')
    
    # Path: G1*G2*G3*1
    # Loops: L1 = -G3*H1 (x2->x3->x2)
    #        L2 = -G2*G3*H2 (x1->x2->x3->x1)
    # Both loops touch the path. Cofactor D1 = 1
    # Delta = 1 - (L1 + L2) = 1 + G3*H1 + G2*G3*H2
    # T = P1 / Delta
    expected = sp.sympify('(G1*G2*G3) / (1 + G3*H1 + G2*G3*H2)')
    assert sp.simplify(res['transfer_function'] - expected) == 0

# --- Example 3: Complex multi-loop SFG ---
def test_example_3():
    sfg = SFGModel()
    # At least 5 nodes, 3 loops, 2 forward paths, non-touching loops
    # Nodes: in, x1, x2, x3, out
    sfg.add_branch('in', 'x1', '1')
    sfg.add_branch('x1', 'x2', 'G1')
    sfg.add_branch('x2', 'x3', 'G2')
    sfg.add_branch('x3', 'out', '1')
    
    # Path 2
    sfg.add_branch('x1', 'x3', 'G3')
    
    # Loop 1: on x2
    sfg.add_branch('x2', 'x2', '-H1')
    
    # Loop 2: on x3
    sfg.add_branch('x3', 'x3', '-H2')
    
    # Loop 3: x1 -> x2 -> x1
    sfg.add_branch('x2', 'x1', '-H3')
    
    solver = MasonSolver(sfg)
    res = solver.solve('in', 'out')
    
    # We just ensure it runs and computes a valid sympy expression
    assert isinstance(res['transfer_function'], sp.Expr)
    
    # Check that non-touching loops exist (L3 and L2 are non-touching, wait L3 uses x1,x2. L2 uses x3. Yes!)
    nt = res['non_touching']
    assert 2 in nt
    assert len(nt[2]) > 0
