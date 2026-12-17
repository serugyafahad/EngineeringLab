import re

from .connectivity import identify_nodes


NAME_PATTERN = re.compile(
    r"^[A-Za-z][A-Za-z0-9_]*$"
)


def generate_netlist(circuit):

    result = identify_nodes(circuit)

    lines = [
        "* EngineeringLab Simulator",
        "* Automatically generated netlist"
    ]

    for component in circuit.components:

        if component.kind == "GND":
            continue

        if component.kind not in ("R", "V", "I", "C", "L", "S"):

            raise ValueError(
                f"Unsupported component: {component.name}"
            )

        if not NAME_PATTERN.fullmatch(
            component.name
        ):

            raise ValueError(
                f"Invalid component name: {component.name}"
            )

        if not component.name.upper().startswith(
            component.kind
        ):

            raise ValueError(
                f"Component type and name mismatch: "
                f"{component.name}"
            )

        if len(component.terminals) != 2:

            raise ValueError(
                f"Invalid terminal count: {component.name}"
            )

        value = str(component.value).strip()

        if (
            not value
            or len(value.split()) != 1
            or ";" in value
            or "#" in value
        ):

            raise ValueError(
                f"Invalid value: {component.name}"
            )

        positive, negative = [
            result.node_of(terminal)
            for terminal in component.terminals
        ]

        lines.append(
            f"{component.name} "
            f"{positive} "
            f"{negative} "
            f"{value}"
        )

    lines.append(".end")

    return "\n".join(lines) + "\n"


# STAGE05_1_REACTIVE_TYPES

# STAGE05_2A_SWITCH_TYPES
