from dataclasses import dataclass

from .circuit import Circuit
from .connectivity import identify_nodes
from .validation import validate_circuit
from .netlist import generate_netlist


class SimulationError(Exception):
    pass


@dataclass
class DCResult:

    circuit: Circuit
    connectivity: object
    netlist: str
    solution: dict
    diagnostics: list

    @property
    def voltages(self):

        return self.solution["voltages"]

    @property
    def currents(self):

        return self.solution["currents"]

    @property
    def powers(self):

        return self.solution["powers"]

    @property
    def branch_voltages(self):

        return self.solution["branch_voltages"]

    @property
    def power_balance(self):

        return self.solution["power_balance"]

    @property
    def kcl_verified(self):

        return all(
            value == 0
            for value in self.solution["kcl"].values()
        )

    @property
    def power_verified(self):

        return self.power_balance == 0

    def terminal_voltage(self, terminal):

        node = self.connectivity.node_of(terminal)

        return self.voltages[node]

    def voltage_between(self, positive, negative):

        return (
            self.terminal_voltage(positive)
            - self.terminal_voltage(negative)
        )

    def component_measurement(self, name):

        name = name.upper()

        return {
            "voltage": self.branch_voltages[name],
            "current": self.currents[name],
            "power": self.powers[name]
        }


class DCEngine:

    def __init__(self, backend=None):

        self.backend = backend

    def run(self, circuit):

        diagnostics = validate_circuit(circuit)

        errors = [
            item.message
            for item in diagnostics
            if item.severity == "ERROR"
        ]

        if errors:

            raise SimulationError(
                "\n".join(errors)
            )

        connectivity = identify_nodes(circuit)

        try:

            netlist = generate_netlist(circuit)

            if self.backend is None:

                from Core.mna_solver import solve_dc

                backend = solve_dc

            else:

                backend = self.backend

            solution = backend(netlist)

        except Exception as error:

            raise SimulationError(
                str(error)
            ) from error

        return DCResult(
            circuit=circuit,
            connectivity=connectivity,
            netlist=netlist,
            solution=solution,
            diagnostics=diagnostics
        )

