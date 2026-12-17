import sympy as sp

from Core.mna_solver import number


def stored_energy(kind, value, voltage, current):

    quantity = number(str(value))

    if quantity <= 0:

        raise ValueError(
            "Reactive value must be positive."
        )

    if kind == "C":

        return sp.simplify(
            quantity * voltage**2 / 2
        )

    if kind == "L":

        return sp.simplify(
            quantity * current**2 / 2
        )

    raise ValueError(
        "Component does not store ideal reactive energy."
    )

