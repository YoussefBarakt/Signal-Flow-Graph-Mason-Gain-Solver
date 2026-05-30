from PyQt5.QtWidgets import QGraphicsView, QGraphicsScene, QUndoStack
from PyQt5.QtGui import QPainter
from PyQt5.QtCore import Qt, QPointF
from graphics_items import Port, ConnectionWire, InputNode, OutputNode, BlockNode, SumNode, BranchNode, BaseNode
from commands import AddNodeCommand, MoveNodeCommand, AddConnectionCommand, DeleteCommand


class BlockDiagramCanvas(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene(self)
        self.scene.setSceneRect(0, 0, 2000, 2000)
        self.setScene(self.scene)
        self.setRenderHint(QPainter.Antialiasing)

        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setStyleSheet("background-color: white;")

        # Live wire being drawn
        self.drawing_connection = None
        self.connection_start_port = None

        self.nodes = []
        self.connections = []

        self.undo_stack = QUndoStack(self)

        self.placement_mode = None      # "Input" | "Output" | "Block" | "Sum" | "Branch" | None
        self.old_node_pos = None        # track position before drag for undo

    # ------------------------------------------------------------------
    # Node factory
    # ------------------------------------------------------------------
    def create_node_instance(self, node_type):
        count = len(self.nodes)
        if node_type == "Input":
            return InputNode(f"R_{count}")
        elif node_type == "Output":
            return OutputNode(f"C_{count}")
        elif node_type == "Block":
            return BlockNode(f"G_{count}")
        elif node_type == "Sum":
            return SumNode(f"Sum_{count}")
        elif node_type == "Branch":
            return BranchNode(f"Br_{count}")
        return None

    # ------------------------------------------------------------------
    # Placement mode
    # ------------------------------------------------------------------
    def set_placement_mode(self, node_type):
        self.placement_mode = node_type
        self.setCursor(Qt.CrossCursor if node_type else Qt.ArrowCursor)

    # ------------------------------------------------------------------
    # Keyboard shortcuts
    # ------------------------------------------------------------------
    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            selected = self.scene.selectedItems()
            if selected:
                cmd = DeleteCommand(self, selected)
                self.undo_stack.push(cmd)
        elif event.modifiers() & Qt.ControlModifier and event.key() == Qt.Key_Z:
            self.undo_stack.undo()
        elif event.modifiers() & Qt.ControlModifier and event.key() == Qt.Key_Y:
            self.undo_stack.redo()
        super().keyPressEvent(event)

    # ------------------------------------------------------------------
    # Helper: find nearest port of a given type within radius
    # ------------------------------------------------------------------
    def _find_port_near(self, scene_pos, radius=20):
        """
        Return the closest Port within `radius` scene-units of `scene_pos`, or None.
        """
        best_port = None
        best_dist = radius

        for item in self.scene.items():
            if isinstance(item, Port):
                dx = item.scenePos().x() - scene_pos.x()
                dy = item.scenePos().y() - scene_pos.y()
                dist = (dx * dx + dy * dy) ** 0.5
                if dist < best_dist:
                    best_dist = dist
                    best_port = item

        return best_port

    # ------------------------------------------------------------------
    # Mouse events
    # ------------------------------------------------------------------
    def mousePressEvent(self, event):
        # ── Placement mode ──
        if self.placement_mode:
            pos = self.mapToScene(event.pos())
            cmd = AddNodeCommand(self, self.placement_mode, pos)
            self.undo_stack.push(cmd)
            self.set_placement_mode(None)
            return

        scene_pos = self.mapToScene(event.pos())

        # ── Check if click is on / near ANY port → start wire ──
        start_port = self._find_port_near(scene_pos, radius=20)
        if start_port is None:
            # Also accept clicking directly on the port item
            for item in self.items(event.pos()):
                if isinstance(item, Port):
                    start_port = item
                    break

        if start_port is not None:
            self.connection_start_port = start_port
            self.drawing_connection = ConnectionWire(start_port)
            self.drawing_connection.temp_end = scene_pos
            self.scene.addItem(self.drawing_connection)
            return

        # ── Track node position before potential drag (for undo) ──
        for item in self.items(event.pos()):
            if isinstance(item, BaseNode):
                self.old_node_pos = item.scenePos()
                break

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drawing_connection:
            scene_pos = self.mapToScene(event.pos())

            # Snap preview to nearest ANY port
            snap_port = self._find_port_near(scene_pos, radius=20)
            if snap_port and snap_port.node != self.connection_start_port.node:
                self.drawing_connection.temp_end = snap_port.scenePos()
            else:
                self.drawing_connection.temp_end = scene_pos

            self.drawing_connection.update_path()
            return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.drawing_connection:
            scene_pos = self.mapToScene(event.pos())

            # ── Snap to ANY port ──
            target_port = self._find_port_near(scene_pos, radius=20)

            # Also accept dropping directly on a BaseNode (use its first input port)
            if target_port is None:
                for item in self.items(event.pos()):
                    if isinstance(item, Port):
                        target_port = item
                        break
                    if isinstance(item, BaseNode) and item.in_ports:
                        target_port = item.in_ports[0]
                        break

            # Validate: target must exist and be on a *different* node
            if (target_port is not None
                    and target_port.node is not self.connection_start_port.node):
                self.scene.removeItem(self.drawing_connection)   # remove temp preview
                
                start_p = self.connection_start_port
                end_p = target_port
                
                # Auto-correct wire direction if drawn backwards (from Input to Output)
                if not start_p.is_output and end_p.is_output:
                    start_p, end_p = end_p, start_p
                    
                cmd = AddConnectionCommand(self, start_p, end_p)
                self.undo_stack.push(cmd)
            else:
                # Invalid drop → discard temp wire
                self.scene.removeItem(self.drawing_connection)

            self.drawing_connection = None
            self.connection_start_port = None
            return

        # ── Detect node move for undo ──
        selected = self.scene.selectedItems()
        if len(selected) == 1 and isinstance(selected[0], BaseNode) and self.old_node_pos:
            new_pos = selected[0].scenePos()
            if new_pos != self.old_node_pos:
                # Qt already moved it; revert then push command so undo works
                selected[0].setPos(self.old_node_pos)
                cmd = MoveNodeCommand(selected[0], self.old_node_pos, new_pos)
                self.undo_stack.push(cmd)
        self.old_node_pos = None

        super().mouseReleaseEvent(event)

    # ------------------------------------------------------------------
    # Clear canvas
    # ------------------------------------------------------------------
    def clear_all(self):
        self.scene.clear()
        self.nodes.clear()
        self.connections.clear()
        self.undo_stack.clear()