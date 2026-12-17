from dataclasses import dataclass

from .connectivity import identify_nodes


@dataclass(frozen=True)
class Diagnostic:

    severity: str

    code: str

    message: str


def validate_circuit(circuit):

    result = identify_nodes(circuit)

    diagnostics = []

    def report(severity, code, message):

        diagnostics.append(
            Diagnostic(
                severity,
                code,
                message
            )
        )

    devices = [
        component
        for component in circuit.components
        if component.kind != "GND"
    ]

    if not devices:

        report(
            "ERROR",
            "EMPTY",
            "The circuit contains no devices."
        )

    if not result.has_ground:

        report(
            "ERROR",
            "NO_GROUND",
            "Add a ground reference."
        )

    graph = {
        node: set()
        for node in result.nodes
    }

    for component in circuit.components:

        if component.kind == "GND":

            if all(
                result.degree[p] == 0
                for p in component.terminals
            ):

                report(
                    "WARNING",
                    "UNUSED_GROUND",
                    f"{component.name} is not wired."
                )

            continue

        if component.kind not in ("R", "V", "I", "C", "L", "S"):

            report(
                "ERROR",
                "UNSUPPORTED_DEVICE",
                f"{component.name}: unsupported device."
            )

        if len(component.terminals) != 2:

            report(
                "ERROR",
                "TERMINAL_COUNT",
                f"{component.name}: invalid terminal count."
            )

            continue

        for index, terminal in enumerate(
            component.terminals
        ):

            if result.degree[terminal] == 0:

                report(
                    "ERROR",
                    "UNCONNECTED_PIN",
                    f"{component.name}: "
                    f"terminal {index + 1} is unconnected."
                )

        a, b = [
            result.node_of(point)
            for point in component.terminals
        ]

        graph[a].add(b)
        graph[b].add(a)

        if a == b:

            severity = (
                "ERROR"
                if component.kind == "V"
                else "WARNING"
            )

            report(
                severity,
                "SHORTED_DEVICE",
                f"{component.name}: both terminals "
                f"are connected to node {a}."
            )

    # Detect circuit islands without a reference.

    reachable = set()

    pending = (
        ["0"]
        if "0" in graph else []
    )

    while pending:

        node = pending.pop()

        if node in reachable:
            continue

        reachable.add(node)

        pending.extend(
            graph[node] - reachable
        )

    if result.has_ground:

        floating = sorted(
            set(graph) - reachable
        )

        if floating:

            report(
                "ERROR",
                "FLOATING_NODES",
                "Nodes without a ground path: "
                + ", ".join(floating)
            )

    for junction in sorted(circuit.junctions):

        if result.degree[junction] <= 1:

            report(
                "WARNING",
                "DANGLING_JUNCTION",
                f"{junction}: dangling junction."
            )

    return diagnostics



# STAGE02_6_VALIDATION

_basic_validation = validate_circuit


def validate_circuit(circuit):

    diagnostics = _basic_validation(circuit)

    result = identify_nodes(circuit)

    graph = {
        node: set()
        for node in result.nodes
    }

    terminal_counts = {
        node: 0
        for node in result.nodes
    }

    for component in circuit.components:

        for terminal in component.terminals:

            node = result.node_of(terminal)

            terminal_counts[node] += 1

        if (
            component.kind in ("R", "V")
            and len(component.terminals) == 2
        ):

            a, b = [
                result.node_of(t)
                for t in component.terminals
            ]

            graph[a].add(b)
            graph[b].add(a)

    reachable = set()

    pending = ["0"] if "0" in graph else []

    while pending:

        node = pending.pop()

        if node in reachable:
            continue

        reachable.add(node)

        pending.extend(
            graph[node] - reachable
        )

    floating = [
        node for node in graph
        if node not in reachable
        and terminal_counts[node] > 0
    ]

    if result.has_ground and floating:

        diagnostics.append(
            Diagnostic(
                "ERROR",
                "NO_DC_REFERENCE",
                "Nodes without a DC voltage reference: "
                + ", ".join(sorted(floating))
            )
        )

    for component in circuit.components:

        if component.kind == "GND":
            continue

        for terminal in component.terminals:

            node = result.node_of(terminal)

            if (
                result.degree[terminal] > 0
                and terminal_counts[node] == 1
            ):

                diagnostics.append(
                    Diagnostic(
                        "ERROR",
                        "DANGLING_TERMINAL",
                        f"{component.name}: "
                        f"terminal leads to an open net ({node})."
                    )
                )

    return diagnostics


# STAGE05_1_REACTIVE_TYPES

# STAGE05_2A_SWITCH_TYPES
