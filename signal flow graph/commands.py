from PyQt5.QtWidgets import QUndoCommand
from PyQt5.QtCore import QPointF

class AddNodeCommand(QUndoCommand):
    def __init__(self, canvas, node_type, pos):
        super().__init__(f"Add {node_type} Node")
        self.canvas = canvas
        self.node_type = node_type
        self.pos = pos
        self.node = None

    def redo(self):
        if not self.node:
            self.node = self.canvas.create_node_instance(self.node_type)
            self.node.setPos(self.pos)
        self.canvas.scene.addItem(self.node)
        self.canvas.nodes.append(self.node)

    def undo(self):
        self.canvas.scene.removeItem(self.node)
        self.canvas.nodes.remove(self.node)

class MoveNodeCommand(QUndoCommand):
    def __init__(self, node, old_pos, new_pos):
        super().__init__(f"Move Node")
        self.node = node
        self.old_pos = QPointF(old_pos)
        self.new_pos = QPointF(new_pos)

    def redo(self):
        self.node.setPos(self.new_pos)
        self.node.update_connected_wires()

    def undo(self):
        self.node.setPos(self.old_pos)
        self.node.update_connected_wires()

class AddConnectionCommand(QUndoCommand):
    def __init__(self, canvas, source_port, target_port):
        super().__init__("Add Connection")
        self.canvas = canvas
        self.source_port = source_port
        self.target_port = target_port
        self.connection = None

    def redo(self):
        from graphics_items import ConnectionWire
        if not self.connection:
            self.connection = ConnectionWire(self.source_port, self.target_port)
        self.canvas.scene.addItem(self.connection)
        self.source_port.add_connection(self.connection)
        self.target_port.add_connection(self.connection)
        self.canvas.connections.append(self.connection)
        self.connection.update_path()

    def undo(self):
        self.canvas.scene.removeItem(self.connection)
        self.source_port.remove_connection(self.connection)
        self.target_port.remove_connection(self.connection)
        self.canvas.connections.remove(self.connection)

class DeleteCommand(QUndoCommand):
    def __init__(self, canvas, items):
        super().__init__("Delete Items")
        self.canvas = canvas
        
        # Determine items to delete. If a node is deleted, its wires must also be deleted.
        self.nodes_to_delete = []
        self.wires_to_delete = set()
        
        from graphics_items import BaseNode, ConnectionWire
        
        for item in items:
            if isinstance(item, BaseNode):
                self.nodes_to_delete.append(item)
                for port in item.in_ports + item.out_ports:
                    for conn in port.connections:
                        self.wires_to_delete.add(conn)
            elif isinstance(item, ConnectionWire):
                self.wires_to_delete.add(item)
                
        self.wires_to_delete = list(self.wires_to_delete)

    def redo(self):
        for wire in self.wires_to_delete:
            if wire in self.canvas.scene.items():
                self.canvas.scene.removeItem(wire)
            wire.source_port.remove_connection(wire)
            wire.target_port.remove_connection(wire)
            if wire in self.canvas.connections:
                self.canvas.connections.remove(wire)
                
        for node in self.nodes_to_delete:
            if node in self.canvas.scene.items():
                self.canvas.scene.removeItem(node)
            if node in self.canvas.nodes:
                self.canvas.nodes.remove(node)

    def undo(self):
        for node in self.nodes_to_delete:
            self.canvas.scene.addItem(node)
            self.canvas.nodes.append(node)
            
        for wire in self.wires_to_delete:
            self.canvas.scene.addItem(wire)
            wire.source_port.add_connection(wire)
            wire.target_port.add_connection(wire)
            self.canvas.connections.append(wire)
            wire.update_path()
