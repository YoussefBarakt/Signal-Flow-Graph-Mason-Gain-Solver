from PyQt5.QtWidgets import (
    QGraphicsItem, QGraphicsEllipseItem, QGraphicsRectItem,
    QGraphicsPathItem, QGraphicsTextItem, QInputDialog
)
from PyQt5.QtGui import (
    QPen, QBrush, QColor, QPainterPath, QPolygonF, QFont, QTransform
)
from PyQt5.QtCore import Qt, QPointF, QRectF
import math


# ══════════════════════════════════════════════════════════════════════
# Port
# ══════════════════════════════════════════════════════════════════════

class Port(QGraphicsEllipseItem):
    """Connection point on a node. Can be input or output."""
    def __init__(self, parent=None, is_output=False, label=""):
        super().__init__(-6, -6, 12, 12, parent)
        self.is_output = is_output
        self.port_type = 'output' if is_output else 'input'
        self.port_label = label
        self.connections = []
        self.node = parent

        self.setBrush(QBrush(QColor("#B0BEC5")))
        self.setPen(QPen(QColor("#78909C"), 1))
        self.setAcceptHoverEvents(True)
        self.setZValue(10)

    def hoverEnterEvent(self, event):
        self.setBrush(QBrush(QColor("#1565C0")))
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        self.setBrush(QBrush(QColor("#B0BEC5")))
        super().hoverLeaveEvent(event)

    def add_connection(self, connection):
        self.connections.append(connection)

    def remove_connection(self, connection):
        if connection in self.connections:
            self.connections.remove(connection)


# ══════════════════════════════════════════════════════════════════════
# ConnectionWire
# ══════════════════════════════════════════════════════════════════════

class ConnectionWire(QGraphicsPathItem):
    """
    Directed wire between two ports.
    - Forward wire (dx>0): straight or Z-shaped.
    - Feedback (dx<=0): cubic Bezier arc below the nodes.
    """
    def __init__(self, source_port, target_port=None):
        super().__init__()
        self.source_port = source_port
        self.target_port = target_port
        self.temp_end = QPointF()

        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.setPen(QPen(QColor("#37474F"), 2))
        self.setZValue(-1)

        self.arrow_angle = 0.0
        self.end_pt = QPointF()

    def set_target(self, target_port):
        self.target_port = target_port
        self.update_path()

    def update_path(self):
        if not self.source_port:
            return

        start = self.source_port.scenePos()
        end = (self.target_port.scenePos() if self.target_port else self.temp_end)
        self.end_pt = end

        x1, y1 = start.x(), start.y()
        x2, y2 = end.x(), end.y()
        dx = x2 - x1
        dy = y2 - y1

        path = QPainterPath(start)

        if dx > 0:
            # Forward wire
            if abs(dy) < 8:
                path.lineTo(x2, y2)
                self.arrow_angle = 0.0
            else:
                midX = (x1 + x2) / 2
                path.lineTo(midX, y1)
                path.lineTo(midX, y2)
                path.lineTo(x2, y2)
                self.arrow_angle = 0.0
        else:
            # Feedback arc (below)
            depth = max(80, abs(dy) * 0.6 + abs(dx) * 0.4)
            cp1 = QPointF(x1 + abs(dx) * 0.25, y1 + depth)
            cp2 = QPointF(x2 - abs(dx) * 0.25, y2 + depth)
            path.cubicTo(cp1, cp2, QPointF(x2, y2))
            if path.length() > 0:
                self.arrow_angle = path.angleAtPercent(0.99)
            else:
                self.arrow_angle = 0.0

        self.setPath(path)

    def paint(self, painter, option, widget):
        color = QColor("blue") if self.isSelected() else QColor("#37474F")
        self.setPen(QPen(color, 2))
        super().paint(painter, option, widget)

        # Draw arrowhead
        if self.target_port or not self.temp_end.isNull():
            painter.save()
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.NoPen)
            painter.translate(self.end_pt.x(), self.end_pt.y())
            painter.rotate(-self.arrow_angle)
            head = QPolygonF([QPointF(0, 0), QPointF(-11, 5), QPointF(-11, -5)])
            painter.drawPolygon(head)
            painter.restore()


# ══════════════════════════════════════════════════════════════════════
# BaseNode
# ══════════════════════════════════════════════════════════════════════

class BaseNode(QGraphicsItem):
    """Abstract base for all nodes (input, output, block, sum, branch)."""
    def __init__(self, name=""):
        super().__init__()
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges)
        self.name = name
        self.in_ports = []
        self.out_ports = []
        self.text_item = QGraphicsTextItem(self.name, self)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionHasChanged:
            self.update_connected_wires()
        return super().itemChange(change, value)

    def update_connected_wires(self):
        for port in self.in_ports + self.out_ports:
            for conn in port.connections:
                conn.update_path()

    def boundingRect(self):
        return QRectF(-40, -20, 80, 40)


# ══════════════════════════════════════════════════════════════════════
# BlockNode
# ══════════════════════════════════════════════════════════════════════

class BlockNode(BaseNode):
    """Rectangular transfer function block."""
    W, H = 110, 50

    def __init__(self, name="G1"):
        super().__init__(name)
        hw, hh = self.W / 2, self.H / 2
        self.rect = QRectF(-hw, -hh, self.W, self.H)

        font = QFont()
        font.setBold(True)
        self.text_item.setFont(font)
        self._center_label()

        # Input port on the left
        in_port = Port(self, is_output=False)
        in_port.setPos(-hw, 0)
        self.in_ports.append(in_port)

        # Output port on the right
        out_port = Port(self, is_output=True)
        out_port.setPos(hw, 0)
        self.out_ports.append(out_port)

    def _center_label(self):
        br = self.text_item.boundingRect()
        self.text_item.setPos(-br.width() / 2, -br.height() / 2)

    def boundingRect(self):
        return QRectF(-self.W / 2 - 6, -self.H / 2 - 6,
                      self.W + 12, self.H + 12)

    def paint(self, painter, option, widget):
        pen = QPen(QColor("#90CAF9"), 2)
        if self.isSelected():
            pen.setStyle(Qt.DashLine)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#E3F2FD")))
        painter.drawRoundedRect(self.rect, 6, 6)

    def mouseDoubleClickEvent(self, event):
        text, ok = QInputDialog.getText(
            None, "Edit Block", "Enter gain (sympy expr):", text=self.name
        )
        if ok and text.strip():
            self.name = text.strip()
            self.text_item.setPlainText(self.name)
            self._center_label()


# ══════════════════════════════════════════════════════════════════════
# InputNode
# ══════════════════════════════════════════════════════════════════════

class InputNode(BaseNode):
    """Green circle – source of the signal. Only output port."""
    R = 25

    def __init__(self, name="R(s)"):
        super().__init__(name)
        self.text_item.setPos(-self.text_item.boundingRect().width() / 2, self.R + 4)

        out_port = Port(self, is_output=True)
        out_port.setPos(self.R, 0)   # right side
        self.out_ports.append(out_port)

    def boundingRect(self):
        return QRectF(-self.R - 4, -self.R - 4,
                      (self.R + 4) * 2, (self.R + 4) * 2 + 20)

    def paint(self, painter, option, widget):
        pen = QPen(QColor("#2E7D32"), 1)
        if self.isSelected():
            pen.setStyle(Qt.DashLine)
            pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#4CAF50")))
        painter.drawEllipse(QRectF(-self.R, -self.R, self.R * 2, self.R * 2))

    def mouseDoubleClickEvent(self, event):
        text, ok = QInputDialog.getText(
            None, "Edit Input", "Enter name:", text=self.name
        )
        if ok and text.strip():
            self.name = text.strip()
            self.text_item.setPlainText(self.name)
            self.text_item.setPos(-self.text_item.boundingRect().width() / 2,
                                  self.R + 4)


# ══════════════════════════════════════════════════════════════════════
# OutputNode (MODIFIED: added an output port for feedback)
# ══════════════════════════════════════════════════════════════════════

class OutputNode(BaseNode):
    """Red circle – sink of the signal. Also has an output port to allow feedback."""
    R = 25

    def __init__(self, name="C(s)"):
        super().__init__(name)
        self.text_item.setPos(-self.text_item.boundingRect().width() / 2, self.R + 4)

        # Input port (left side) – signal comes from the forward path
        in_port = Port(self, is_output=False)
        in_port.setPos(-self.R, 0)
        self.in_ports.append(in_port)

        # Output port (right side) – allows feedback connection
        out_port = Port(self, is_output=True)
        out_port.setPos(self.R, 0)
        self.out_ports.append(out_port)

    def boundingRect(self):
        return QRectF(-self.R - 4, -self.R - 4,
                      (self.R + 4) * 2 + 20, (self.R + 4) * 2 + 20)

    def paint(self, painter, option, widget):
        pen = QPen(QColor("#B71C1C"), 1)
        if self.isSelected():
            pen.setStyle(Qt.DashLine)
            pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#E53935")))
        painter.drawEllipse(QRectF(-self.R, -self.R, self.R * 2, self.R * 2))

    def mouseDoubleClickEvent(self, event):
        text, ok = QInputDialog.getText(
            None, "Edit Output", "Enter name:", text=self.name
        )
        if ok and text.strip():
            self.name = text.strip()
            self.text_item.setPlainText(self.name)
            self.text_item.setPos(-self.text_item.boundingRect().width() / 2,
                                  self.R + 4)


# ══════════════════════════════════════════════════════════════════════
# SumNode
# ══════════════════════════════════════════════════════════════════════

class SumNode(BaseNode):
    """Summing junction (circle with Σ). Ports: left input, bottom input, right output."""
    R = 22

    def __init__(self, name="Sum"):
        super().__init__(name)

        self.text_item.setPlainText("Σ")
        font = QFont()
        font.setPointSize(13)
        font.setBold(True)
        self.text_item.setFont(font)
        self.text_item.setDefaultTextColor(QColor("#455A64"))
        br = self.text_item.boundingRect()
        self.text_item.setPos(-br.width() / 2, -br.height() / 2)

        self.port_signs = {"left": "+", "bottom": "-"}  # default signs

        self.left_in = Port(self, is_output=False, label="left")
        self.left_in.setPos(-self.R, 0)
        self.in_ports.append(self.left_in)

        self.bottom_in = Port(self, is_output=False, label="bottom")
        self.bottom_in.setPos(0, self.R)
        self.in_ports.append(self.bottom_in)

        self.right_out = Port(self, is_output=True)
        self.right_out.setPos(self.R, 0)
        self.out_ports.append(self.right_out)

    def boundingRect(self):
        return QRectF(-self.R - 4, -self.R - 4,
                      (self.R + 4) * 2, (self.R + 4) * 2)

    def paint(self, painter, option, widget):
        pen = QPen(QColor("#90CAF9"), 2)
        if self.isSelected():
            pen.setStyle(Qt.DashLine)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("white")))
        painter.drawEllipse(QRectF(-self.R, -self.R, self.R * 2, self.R * 2))

        # Draw port sign labels
        painter.setPen(QPen(QColor("#37474F"), 1))
        painter.drawText(QRectF(-self.R + 3, -10, 12, 20),
                         Qt.AlignCenter, self.port_signs["left"])
        painter.drawText(QRectF(-6, self.R - 14, 12, 14),
                         Qt.AlignCenter, self.port_signs["bottom"])

    def mouseDoubleClickEvent(self, event):
        text, ok = QInputDialog.getText(
            None, "Edit Sum Node",
            "Enter signs (left,bottom) e.g. +,-:",
            text=f"{self.port_signs['left']},{self.port_signs['bottom']}"
        )
        if ok and text:
            parts = [p.strip() for p in text.split(',')]
            if len(parts) == 2:
                self.port_signs["left"] = parts[0]
                self.port_signs["bottom"] = parts[1]
                self.update()


# ══════════════════════════════════════════════════════════════════════
# BranchNode
# ══════════════════════════════════════════════════════════════════════

class BranchNode(BaseNode):
    """Take‑off point (black dot). Input on left, output on right."""
    def __init__(self, name="Br"):
        super().__init__(name)
        self.text_item.hide()

        in_port = Port(self, is_output=False)
        in_port.setPos(-10, 0)   # left side
        self.in_ports.append(in_port)

        out_port = Port(self, is_output=True)
        out_port.setPos(10, 0)   # right side
        self.out_ports.append(out_port)

    def boundingRect(self):
        return QRectF(-14, -14, 28, 28)

    def paint(self, painter, option, widget):
        if self.isSelected():
            painter.setPen(QPen(QColor("#1565C0"), 2, Qt.DashLine))
        else:
            painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor("#37474F")))
        painter.drawEllipse(QRectF(-7, -7, 14, 14))
    