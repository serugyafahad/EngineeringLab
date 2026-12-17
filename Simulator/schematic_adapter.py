from Simulator.Engine.circuit import (
    Circuit,
    Component
)

from Simulator.wiring import Terminal

from Simulator.junctions import JunctionItem


def circuit_from_canvas(canvas):

    circuit = Circuit()

    terminal_ids = {}

    junction_ids = {}

    components = sorted(
        canvas.components(),
        key=lambda component: component.name
    )

    for item in components:

        terminals = tuple(
            f"C:{item.name}:{index}"
            for index in range(
                len(item.pins())
            )
        )

        component = Component(
            name=item.name,
            kind={
                "RVM": "R",
                "VAM": "V",
                "RV": "R",
                "RT": "R",
                "RD": "R"
            }.get(
                item.kind,
                "S" if item.kind.startswith("S")
                else item.kind
            ),
            value={
                "RVM": "10meg",
                "VAM": "0"
            }.get(item.kind, str(item.value)),
            terminals=terminals
        )

        circuit.add_component(component)

        for index, identity in enumerate(
            terminals
        ):

            terminal_ids[
                (id(item), index)
            ] = identity

    for junction in canvas.junctions:

        identity = f"J:{junction.name}"

        junction_ids[id(junction)] = identity

        circuit.junctions.add(identity)

    def resolve(endpoint):

        if isinstance(endpoint, Terminal):

            return terminal_ids[
                (
                    id(endpoint.component),
                    endpoint.index
                )
            ]

        if isinstance(endpoint, JunctionItem):

            return junction_ids[id(endpoint)]

        raise ValueError(
            "Unknown electrical endpoint."
        )

    for wire in canvas.wires:

        circuit.add_connection(
            resolve(wire.start),
            resolve(wire.end)
        )

    return circuit


# STAGE05_2A_SWITCH_ADAPTER
