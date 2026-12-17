from dataclasses import dataclass

import sympy as sp


@dataclass(frozen=True)
class WattmeterReading:

    voltage: object
    current: object
    power: object
    positive_node: str
    negative_node: str
    branch: str


@dataclass(frozen=True)
class ComponentPower:

    name: str
    voltage: object
    current: object
    power: object
    direction: str


@dataclass
class PowerReport:

    components: list
    supplied: object
    absorbed: object
    balance: object
    kcl_verified: bool

    @property
    def verified(self):

        return (
            sp.simplify(self.balance) == 0
            and self.kcl_verified
        )


class PowerEngine:

    @staticmethod
    def measure_nodes(
        result,
        positive_node,
        negative_node,
        branch
    ):

        branch = branch.upper()

        voltage = sp.simplify(
            result.voltages[positive_node]
            - result.voltages[negative_node]
        )

        current = sp.simplify(
            result.currents[branch]
        )

        power = sp.simplify(
            voltage * current
        )

        return WattmeterReading(
            voltage,
            current,
            power,
            positive_node,
            negative_node,
            branch
        )

    @staticmethod
    def measure(
        result,
        positive_terminal,
        negative_terminal,
        branch
    ):

        positive = result.connectivity.node_of(
            positive_terminal
        )

        negative = result.connectivity.node_of(
            negative_terminal
        )

        return PowerEngine.measure_nodes(
            result,
            positive,
            negative,
            branch
        )

    @staticmethod
    def analyze(result):

        components = []

        supplied = sp.S.Zero

        absorbed = sp.S.Zero

        for name in sorted(result.currents):

            voltage = sp.simplify(
                result.branch_voltages[name]
            )

            current = sp.simplify(
                result.currents[name]
            )

            power = sp.simplify(
                voltage * current
            )

            if power > 0:

                absorbed += power
                direction = "Absorbed"

            elif power < 0:

                supplied -= power
                direction = "Supplied"

            else:

                direction = "Zero"

            components.append(
                ComponentPower(
                    name,
                    voltage,
                    current,
                    power,
                    direction
                )
            )

        balance = sp.simplify(
            absorbed - supplied
        )

        return PowerReport(
            components,
            sp.simplify(supplied),
            sp.simplify(absorbed),
            balance,
            result.kcl_verified
        )

