import sys
import sympy as sp
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QTextEdit, QSplitter, QTabWidget, QToolBar, QAction, QMessageBox
)
from PyQt5.QtCore import Qt

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.pyplot as plt

from canvas import BlockDiagramCanvas
from sfg_converter import SFGConverter
from mason_solver import MasonSolver
from visualizer import SFGVisualizer

class SFGGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SFG Project")
        self.resize(1400, 800)
        
        self.init_ui()
        
    def init_ui(self):
        # Toolbar
        toolbar = QToolBar("Main Toolbar")
        self.addToolBar(toolbar)
        
        analyze_action = QAction("▶ Analyze", self)
        analyze_action.triggered.connect(self.on_analyze)
        toolbar.addAction(analyze_action)
        
        undo_action = QAction("↩ Undo", self)
        undo_action.triggered.connect(self.on_undo)
        toolbar.addAction(undo_action)
        
        redo_action = QAction("↪ Redo", self)
        redo_action.triggered.connect(self.on_redo)
        toolbar.addAction(redo_action)
        
        clear_action = QAction("🗑 Clear All", self)
        clear_action.triggered.connect(self.on_clear)
        toolbar.addAction(clear_action)
        
        # Central Splitter
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)
        
        # --- Left Panel: Components Palette ---
        palette_panel = QWidget()
        palette_panel.setMinimumWidth(200)
        palette_panel.setMaximumWidth(250)
        palette_layout = QVBoxLayout(palette_panel)
        palette_layout.setAlignment(Qt.AlignTop)
        
        lbl = QLabel("COMPONENTS")
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("font-weight: bold; color: gray; margin-bottom: 10px; margin-top: 10px;")
        palette_layout.addWidget(lbl)
        
        # Helper function for styling buttons
        def style_btn(bg_color):
            return f"""
                QPushButton {{
                    background-color: {bg_color};
                    color: black;
                    border-radius: 12px;
                    height: 55px;
                    font-weight: bold;
                    font-size: 14px;
                    text-align: left;
                    padding-left: 20px;
                    margin-bottom: 5px;
                }}
                QPushButton:hover {{
                    border: 2px solid gray;
                }}
            """
            
        btn_input = QPushButton("○— Input")
        btn_input.setStyleSheet(style_btn("#A8D5A2"))
        btn_input.clicked.connect(lambda: self.canvas.set_placement_mode("Input"))
        palette_layout.addWidget(btn_input)
        
        btn_output = QPushButton("—○ Output")
        btn_output.setStyleSheet(style_btn("#E8857A"))
        btn_output.clicked.connect(lambda: self.canvas.set_placement_mode("Output"))
        palette_layout.addWidget(btn_output)
        
        btn_block = QPushButton("□ Block")
        btn_block.setStyleSheet(style_btn("#87CEEB"))
        btn_block.clicked.connect(lambda: self.canvas.set_placement_mode("Block"))
        palette_layout.addWidget(btn_block)
        
        btn_sum = QPushButton("⊕ Sum")
        btn_sum.setStyleSheet(style_btn("#F5C842"))
        btn_sum.clicked.connect(lambda: self.canvas.set_placement_mode("Sum"))
        palette_layout.addWidget(btn_sum)
        
        btn_branch = QPushButton("• Branch")
        btn_branch.setStyleSheet(style_btn("#B39DDB"))
        btn_branch.clicked.connect(lambda: self.canvas.set_placement_mode("Branch"))
        palette_layout.addWidget(btn_branch)
        
        hint_lbl = QLabel("Click to place · Drag to position")
        hint_lbl.setAlignment(Qt.AlignCenter)
        hint_lbl.setStyleSheet("color: #999; font-size: 12px; margin-top: 20px;")
        palette_layout.addWidget(hint_lbl)
        
        palette_layout.addStretch()
        
        # --- Center Panel: Canvas ---
        self.canvas = BlockDiagramCanvas()
        
        # --- Right Panel: Tabs ---
        right_panel = QWidget()
        right_panel.setMinimumWidth(400)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.tabs = QTabWidget()
        right_layout.addWidget(self.tabs)
        
        # Tab 1: SFG Graph (Visualizer)
        self.tab_sfg = QWidget()
        self.tab_sfg_layout = QVBoxLayout(self.tab_sfg)
        self.figure, self.ax = plt.subplots(figsize=(4, 4))
        self.sfg_canvas = FigureCanvas(self.figure)
        self.tab_sfg_layout.addWidget(self.sfg_canvas)
        self.tabs.addTab(self.tab_sfg, "SFG Graph")
        
        # Tab 2: Transfer Fn
        self.tab_tf = QWidget()
        self.tab_tf_layout = QVBoxLayout(self.tab_tf)
        self.tf_label = QLabel("Run Analyze to see Transfer Function.")
        self.tf_label.setAlignment(Qt.AlignCenter)
        font = self.tf_label.font()
        font.setPointSize(18)
        font.setBold(True)
        self.tf_label.setFont(font)
        self.tab_tf_layout.addWidget(self.tf_label)
        self.tabs.addTab(self.tab_tf, "Transfer Fn")
        
        # Tab 3: Analysis Details
        self.tab_details = QWidget()
        self.tab_details_layout = QVBoxLayout(self.tab_details)
        self.details_text = QTextEdit()
        self.details_text.setReadOnly(True)
        self.details_text.setStyleSheet("font-family: monospace;")
        self.tab_details_layout.addWidget(self.details_text)
        self.tabs.addTab(self.tab_details, "Analysis Details")
        
        # Tab 4: About
        self.tab_about = QWidget()
        self.tab_about_layout = QVBoxLayout(self.tab_about)
        about_lbl = QLabel("SFG Project\n\nDrag-and-Drop Block Diagram Editor\nComputes Transfer Functions via Mason's Gain Formula.")
        about_lbl.setAlignment(Qt.AlignCenter)
        self.tab_about_layout.addWidget(about_lbl)
        self.tabs.addTab(self.tab_about, "About This Project")
        
        # Add to splitter
        splitter.addWidget(palette_panel)
        splitter.addWidget(self.canvas)
        splitter.addWidget(right_panel)
        
        # Initial sizes
        splitter.setSizes([200, 800, 400])

    def on_undo(self):
        self.canvas.undo_stack.undo()

    def on_redo(self):
        self.canvas.undo_stack.redo()

    def on_clear(self):
        reply = QMessageBox.question(self, 'Clear All', 'Are you sure you want to clear the entire canvas?', 
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.canvas.clear_all()
            self.tf_label.setText("Run Analyze to see Transfer Function.")
            self.details_text.clear()
            self.ax.clear()
            self.sfg_canvas.draw()

    def on_analyze(self):
        sfg, inputs, outputs = SFGConverter.convert(self.canvas)
        
        if not inputs or not outputs:
            QMessageBox.warning(self, "Warning", "You need at least one Input and one Output node to analyze.")
            return
            
        in_node = inputs[0]
        out_node = outputs[0]
        
        solver = MasonSolver(sfg)
        try:
            results = solver.solve(in_node, out_node)
            
            # Update TF Tab
            tf_expr = results['transfer_function']
            self.tf_label.setText(f"T(s) = {tf_expr}")
            
            # Update Details Tab
            text = []
            text.append(f"Input: {in_node}  |  Output: {out_node}\n")
            
            text.append("=== Forward Paths ===")
            paths = results['paths']
            if not paths:
                text.append("None found.")
            else:
                for i, (path, gain) in enumerate(paths, 1):
                    path_str = " -> ".join(path)
                    text.append(f"P{i}: {path_str}  [Gain: {gain}]")
            text.append("")
            
            text.append("=== Individual Loops ===")
            loops = results['loops']
            if not loops:
                text.append("None found.")
            else:
                for i, (loop, gain) in enumerate(loops, 1):
                    loop_str = " -> ".join(loop + [loop[0]])
                    text.append(f"L{i}: {loop_str}  [Gain: {gain}]")
            text.append("")
            
            text.append("=== Non-Touching Loops ===")
            nt_loops = results['non_touching']
            if not nt_loops:
                text.append("None found.")
            else:
                for size in sorted(nt_loops.keys()):
                    combos = nt_loops[size]
                    if combos:
                        text.append(f"Size {size}:")
                        for indices, gain in combos:
                            indices_str = ", ".join([f"L{idx+1}" for idx in indices])
                            text.append(f"  ({indices_str})  [Product: {gain}]")
            text.append("")
            
            text.append("=== Determinant (Δ) ===")
            text.append(f"Δ = {results['delta_simplified']}")
            text.append("")
            
            text.append("=== Cofactors (Δ_k) ===")
            for i, cof in enumerate(results['cofactors'], 1):
                text.append(f"Δ_{i}: {cof}")
            text.append("")
            
            text.append("=== Transfer Function T(s) ===")
            text.append(str(tf_expr))
            
            self.details_text.setPlainText("\n".join(text))
            
            # Update SFG Graph Tab
            visualizer = SFGVisualizer(sfg)
            visualizer.draw(self.ax, in_node, out_node)
            self.sfg_canvas.draw()
            
            # Switch to TF tab
            self.tabs.setCurrentIndex(1)
            
        except Exception as e:
            QMessageBox.critical(self, "Solver Error", f"An error occurred during analysis:\n{str(e)}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SFGGUI()
    window.show()
    sys.exit(app.exec_())
