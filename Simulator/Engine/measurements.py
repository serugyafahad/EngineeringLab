from dataclasses import dataclass

import sympy as sp


@dataclass(frozen=True)
class Measurement:

    quantity: str
    value: object
    unit: str
    description: str


class MeasurementEngine:

    @staticmethod
    def voltage(result, positive, negative):

        value = result.voltage_between(
            positive,
            negative
        )

        node_p = result.connectivity.node_of(
            positive
        )

        node_n = result.connectivity.node_of(
            negative
        )

        return Measurement(
            "DC Voltage",
            sp.simplify(value),
            "V",
            f"V({node_p}) - V({node_n})"
        )

    @staticmethod
    def current(result, name):

        name = name.upper()

        values = result.component_measurement(
            name
        )

        return Measurement(
            "DC Current",
            sp.simplify(values["current"]),
            "A",
            f"{name}: terminal 1 to terminal 2"
        )

    @staticmethod
    def resistance(circuit, name):

        from Core.mna_solver import number

        component = next(
            (
                item
                for item in circuit.components
                if item.name.upper() == name.upper()
            ),
            None
        )

        if component is None:

            raise ValueError(
                "Component not found."
            )

        if component.kind != "R":

            raise ValueError(
                "Select a resistor for this measurement."
            )

        value = number(
            str(component.value)
        )

        if value <= 0:

            raise ValueError(
                "Resistance must be positive."
            )

        return Measurement(
            "Resistance",
            value,
            "Ohm",
            f"{component.name}: component resistance"
        )

    @staticmethod
    def power(result, name):

        name = name.upper()

        values = result.component_measurement(
            name
        )

        value = sp.simplify(
            values["power"]
        )

        direction = (
            "Absorbed"
            if value > 0
            else "Supplied"
            if value < 0
            else "Zero"
        )

        return Measurement(
            "DC Power",
            value,
            "W",
            f"{name}: {direction} power"
        )

