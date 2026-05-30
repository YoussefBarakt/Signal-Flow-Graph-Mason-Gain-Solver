import sympy as sp
from sfg_model import SFGModel
from graphics_items import InputNode, OutputNode, SumNode, BlockNode, BranchNode

class SFGConverter:
    @staticmethod
    def convert(canvas):
        sfg = SFGModel()
        input_nodes = []
        output_nodes = []
        real_node_items = []
        for item in canvas.nodes:
            if isinstance(item, (InputNode, OutputNode, SumNode, BranchNode)):
                sfg.add_node(item.name)
                real_node_items.append(item)
                if isinstance(item, InputNode):
                    input_nodes.append(item.name)
                elif isinstance(item, OutputNode):
                    output_nodes.append(item.name)

        for start_item in real_node_items:
            all_ports = start_item.in_ports + start_item.out_ports
            for port in all_ports:
                for wire in port.connections:
                    if wire.source_port is not port:
                        continue
                    if wire.target_port is None:
                        continue
                    stack = [(wire.target_port, sp.Integer(1), frozenset())]
                    while stack:
                        curr_port, gain, visited_blocks = stack.pop()
                        if curr_port is None:
                            continue
                        curr_item = curr_port.node
                        if curr_item is start_item:
                            continue
                        if isinstance(curr_item, (InputNode, OutputNode, SumNode, BranchNode)):
                            final_gain = gain
                            if isinstance(curr_item, SumNode):
                                label = getattr(curr_port, 'port_label', '')
                                sign_str = curr_item.port_signs.get(label, '+')
                                final_gain = gain * (sp.Integer(1) if sign_str == '+' else sp.Integer(-1))
                            sfg.add_branch(start_item.name, curr_item.name, str(final_gain))
                        elif isinstance(curr_item, BlockNode):
                            block_id = id(curr_item)
                            if block_id in visited_blocks:
                                continue
                            new_visited = visited_blocks | {block_id}
                            try:
                                block_gain = sp.sympify(curr_item.name)
                            except Exception:
                                block_gain = sp.Symbol(curr_item.name)
                            new_gain = gain * block_gain
                            for bp in curr_item.in_ports + curr_item.out_ports:
                                for bw in bp.connections:
                                    if bw.source_port is bp and bw.target_port is not None:
                                        stack.append((bw.target_port, new_gain, new_visited))
        return sfg, input_nodes, output_nodes
