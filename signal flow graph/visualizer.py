import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch
import networkx as nx
from collections import deque
import math


class SFGVisualizer:
    """
    Renders the Signal Flow Graph in academic control-systems textbook style:

    Layout
    ──────
    • All nodes sit on one horizontal axis (y = 0)
    • BFS from source determines left-to-right order
    • Sink is always the rightmost node

    Edges
    ──────
    • Forward edges  (x_target > x_source)  → arc ABOVE the line
    • Feedback edges (x_target ≤ x_source)  → arc BELOW the line
    • Self-loops                              → small circle above the node
    • Parallel edges between the same pair   → offset arcs so labels don't overlap
    """

    def __init__(self, sfg):
        self.sfg = sfg

    # ──────────────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────────────

    def _build_nx(self):
        G = nx.MultiDiGraph()          # MultiDiGraph allows parallel edges
        for node in self.sfg.nodes:
            G.add_node(node)
        for (u, v), gain in self.sfg.branches.items():
            G.add_edge(u, v, gain=str(gain))
        return G

    def _bfs_rank(self, G, source):
        rank   = {source: 0}
        queue  = deque([source])
        visited = {source}
        while queue:
            node = queue.popleft()
            for nbr in G.successors(node):
                if nbr not in visited:
                    visited.add(nbr)
                    rank[nbr] = rank[node] + 1
                    queue.append(nbr)
        max_r = max(rank.values()) if rank else 0
        for n in G.nodes():
            if n not in rank:
                rank[n] = max_r + 1
        return rank

    # ──────────────────────────────────────────────────────────────────
    # Main draw
    # ──────────────────────────────────────────────────────────────────

    def draw(self, ax: plt.Axes, source_id: str = None, sink_id: str = None):
        ax.clear()

        if not self.sfg.nodes:
            ax.text(0.5, 0.5, "Empty Graph",
                    ha='center', va='center', transform=ax.transAxes)
            ax.axis('off')
            return

        G = self._build_nx()

        # ── 1. BFS-based horizontal layout ────────────────────────────
        if source_id and source_id in G:
            rank = self._bfs_rank(G, source_id)
        else:
            rank = {n: i for i, n in enumerate(list(G.nodes()))}

        if sink_id and sink_id in G:
            rank[sink_id] = max(rank.values()) + 1

        sorted_nodes = sorted(G.nodes(), key=lambda n: (rank[n], str(n)))

        X_GAP = 3.0
        pos = {n: (i * X_GAP, 0.0) for i, n in enumerate(sorted_nodes)}
        NODE_R = 0.32

        # ── 2. Figure setup ────────────────────────────────────────────
        n = len(sorted_nodes)
        fig_w = max(10, n * X_GAP + 2)
        ax.figure.set_size_inches(fig_w, 6)
        ax.set_aspect('equal')
        ax.axis('off')
        ax.set_title("Signal Flow Graph", fontsize=11, pad=14)

        # Reference horizontal line
        if n > 1:
            xs = [pos[sorted_nodes[0]][0], pos[sorted_nodes[-1]][0]]
            ax.plot(xs, [0, 0], color="#BDBDBD", lw=0.8, zorder=0)

        # ── 3. Draw edges ──────────────────────────────────────────────
        # Collect all edges (u, v, gain) from the MultiDiGraph
        all_edges = []
        for u, v, data in G.edges(data=True):
            all_edges.append((u, v, data.get('gain', '1')))

        # Group by (u, v) to offset parallel arcs
        from collections import defaultdict
        pair_idx = defaultdict(int)   # tracks how many edges drawn per (u,v)

        for u, v, gain_label in all_edges:
            x1, y1 = pos[u]
            x2, y2 = pos[v]

            # ── Self-loop ──────────────────────────────────────────────
            if u == v:
                loop_r   = 0.55
                loop_cx  = x1
                loop_cy  = y1 + NODE_R + loop_r
                circle   = plt.Circle((loop_cx, loop_cy), loop_r,
                                      fill=False, color="black", lw=1.3, zorder=2)
                ax.add_patch(circle)
                # Arrowhead at the bottom of the loop
                ax.annotate("",
                    xy=(x1 + 0.02, y1 + NODE_R),
                    xytext=(x1 - 0.02, y1 + NODE_R),
                    arrowprops=dict(arrowstyle="-|>", color="black",
                                    lw=1.3, mutation_scale=12),
                    zorder=3)
                ax.text(loop_cx, loop_cy + loop_r + 0.18, gain_label,
                        ha='center', va='bottom', fontsize=9, zorder=5,
                        bbox=dict(boxstyle='round,pad=0.15',
                                  fc='white', alpha=0.85, ec='none'))
                continue

            idx   = pair_idx[(u, v)]
            pair_idx[(u, v)] += 1

            dx    = x2 - x1
            span  = abs(dx)
            base_rad = max(0.22, min(0.55, 0.12 + 0.07 * (span / X_GAP)))
            # Offset parallel edges so they don't overlap
            rad_offset = idx * 0.18

            is_forward = x2 > x1

            if is_forward:
                # Above the axis — rad is negative for upward arc
                rad = -(base_rad + rad_offset)
                label_y = abs(rad) * span * 0.42 + 0.28 + rad_offset * 0.5
                patch = FancyArrowPatch(
                    posA=(x1, y1), posB=(x2, y2),
                    connectionstyle=f"arc3,rad={rad}",
                    arrowstyle="-|>", mutation_scale=13,
                    color="black", lw=1.3, zorder=2
                )
                ax.add_patch(patch)
                lx = (x1 + x2) / 2
                ax.text(lx, label_y, gain_label,
                        ha='center', va='bottom', fontsize=9, zorder=5,
                        bbox=dict(boxstyle='round,pad=0.15',
                                  fc='white', alpha=0.85, ec='none'))
            else:
                # Below the axis — rad is positive for downward arc
                rad = base_rad + rad_offset
                label_y = -(rad * span * 0.42 + 0.28 + rad_offset * 0.5)
                patch = FancyArrowPatch(
                    posA=(x1, y1), posB=(x2, y2),
                    connectionstyle=f"arc3,rad={rad}",
                    arrowstyle="-|>", mutation_scale=13,
                    color="black", lw=1.3, zorder=2
                )
                ax.add_patch(patch)
                lx = (x1 + x2) / 2
                ax.text(lx, label_y, gain_label,
                        ha='center', va='top', fontsize=9, zorder=5,
                        bbox=dict(boxstyle='round,pad=0.15',
                                  fc='white', alpha=0.85, ec='none'))

        # ── 4. Draw nodes ──────────────────────────────────────────────
        for node in sorted_nodes:
            x, y = pos[node]

            if node == source_id:
                face, edge_c = "#4CAF50", "#1B5E20"
                text_color   = "white"
            elif node == sink_id:
                face, edge_c = "#E53935", "#B71C1C"
                text_color   = "white"
            else:
                face, edge_c = "white", "#37474F"
                text_color   = "#212121"

            circle = plt.Circle((x, y), NODE_R,
                                 facecolor=face, edgecolor=edge_c,
                                 linewidth=1.8, zorder=4)
            ax.add_patch(circle)

            # Node label below the circle
            ax.text(x, y - NODE_R - 0.20, str(node),
                    ha='center', va='top', fontsize=9,
                    fontweight='bold', zorder=6, color="#212121")

        # ── 5. Axis limits ─────────────────────────────────────────────
        if sorted_nodes:
            min_x = pos[sorted_nodes[0]][0]
            max_x = pos[sorted_nodes[-1]][0]
            ax.set_xlim(min_x - 1.5, max_x + 1.5)
        ax.set_ylim(-4.0, 4.0)