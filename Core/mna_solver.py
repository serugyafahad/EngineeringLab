import re
from dataclasses import dataclass
import sympy as sp


PREFIXES = {
    "": 1,
    "t": 10**12,
    "g": 10**9,
    "meg": 10**6,
    "k": 10**3,
    "m": sp.Rational(1, 10**3),
    "u": sp.Rational(1, 10**6),
    "n": sp.Rational(1, 10**9),
    "p": sp.Rational(1, 10**12),
    "f": sp.Rational(1, 10**15)
}


@dataclass
class Component:
    name: str
    kind: str
    positive: str
    negative: str
    value: object
    control: tuple = ()


def number(text):
    text = text.replace("µ", "u").replace("μ", "u")

    if len(text) > 50:
        raise ValueError("Numeric input too long")

    match = re.fullmatch(
        r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)"
        r"(?:[eE][+-]?\d+)?"
        r"(?:/[+-]?\d+)?)"
        r"(meg|[tgkmunpf])?",
        text,
        re.IGNORECASE
    )

    if not match:
        raise ValueError(f"Invalid component value: {text}")

    exponent = re.search(r"[eE]([+-]?\d+)", match[1])

    if exponent and abs(int(exponent[1])) > 100:
        raise ValueError("Numeric exponent too large")

    result = sp.Rational(match[1])
    result *= PREFIXES[(match[2] or "").lower()]

    if not result.is_finite:
        raise ValueError("Component value must be finite")

    return result


def parse_netlist(text):

    components = []
    names = set()

    for line_number, line in enumerate(
        text.splitlines(), 1
    ):

        line = line.split(";")[0].strip()

        if not line or line.startswith(("*", "#")):
            continue

        if line.lower() in (".end", ".op"):
            continue

        parts = line.split()

        name = parts[0].upper()
        kind = name[0]

        if name in names:
            raise ValueError(
                f"Line {line_number}: Duplicate {name}"
            )

        # STAGE05_2A_IDEAL_SWITCHES

        if kind == "S":

            if len(parts) != 4:

                raise ValueError(
                    f"{name}: Expected two nodes and a state."
                )

            state = number(parts[-1])

            if state not in (0, 1):

                raise ValueError(
                    f"{name}: Switch state must be 0 or 1."
                )

            # Open: zero current source.
            # Closed: zero voltage source.

            components.append(Component(
                name,
                "V" if state == 1 else "I",
                parts[1],
                parts[2],
                sp.S.Zero,
                ()
            ))

            names.add(name)

            continue

        expected = {
            "R": 4, "V": 4, "I": 4, "C": 4, "L": 4,
            "E": 6, "G": 6,
            "F": 5, "H": 5
        }

        if kind not in expected:
            raise ValueError(
                f"Unsupported component: {name}"
            )

        if len(parts) != expected[kind]:
            raise ValueError(
                f"Incorrect syntax at line {line_number}"
            )

        value = number(parts[-1])

        if kind in ("R", "C", "L") and value <= 0:

            quantity = {
                "R": "Resistance",
                "C": "Capacitance",
                "L": "Inductance"
            }[kind]

            raise ValueError(
                f"{name}: {quantity} must be positive"
            )

        control = tuple(parts[3:-1])

        if kind in ("F", "H"):
            control = (control[0].upper(),)

        components.append(Component(
            name, kind, parts[1], parts[2],
            value, control
        ))

        names.add(name)

    if not components:
        raise ValueError("Circuit is empty")

    if len(components) > 100:
        raise ValueError("Maximum 100 components")

    return components


def solve_dc(text):

    components = parse_netlist(text)

    nodes = set()

    for c in components:
        nodes.update([c.positive, c.negative])

        if c.kind in ("E", "G"):
            nodes.update(c.control)

    if "0" not in nodes:
        raise ValueError(
            "Ground node 0 is required"
        )

    nodes = sorted(nodes - {"0"})

    node_index = {
        name: i for i, name in enumerate(nodes)
    }

    # Components requiring additional current unknowns

    voltage_branches = [
        c for c in components
        if c.kind in ("V", "E", "H", "L")
    ]

    n = len(nodes)
    m = len(voltage_branches)

    if n + m == 0:
        raise ValueError("No circuit unknowns")

    branch_index = {
        c.name: n + i
        for i, c in enumerate(voltage_branches)
    }

    A = sp.zeros(n + m, n + m)
    z = sp.zeros(n + m, 1)

    def node(name):
        return node_index.get(name)

    def stamp(row, col, value):
        if row is not None and col is not None:
            A[row, col] += value

    def inject(row, value):
        if row is not None:
            z[row, 0] += value

    # Construct MNA matrix

    for c in components:

        p = node(c.positive)
        q = node(c.negative)
        value = c.value

        if c.kind == "R":

            g = 1 / value

            stamp(p, p, g)
            stamp(q, q, g)
            stamp(p, q, -g)
            stamp(q, p, -g)

        elif c.kind == "C":

            # Ideal capacitor at DC steady state.
            # Its terminal nodes remain in the matrix.
            pass

        elif c.kind == "I":

            # Current flows from positive to negative node

            inject(p, -value)
            inject(q, value)

        elif c.kind in ("V", "E", "H", "L"):

            k = branch_index[c.name]

            stamp(p, k, 1)
            stamp(q, k, -1)

            stamp(k, p, 1)
            stamp(k, q, -1)

            if c.kind == "V":
                inject(k, value)

            elif c.kind == "L":

                # Ideal inductor at DC steady state.
                inject(k, sp.S.Zero)

            elif c.kind == "E":

                cp, cn = map(node, c.control)

                stamp(k, cp, -value)
                stamp(k, cn, value)

            elif c.kind == "H":

                control = c.control[0]

                if control not in branch_index:
                    raise ValueError(
                        f"{c.name}: Invalid control branch"
                    )

                stamp(
                    k, branch_index[control], -value
                )

        elif c.kind == "G":

            cp, cn = map(node, c.control)

            stamp(p, cp, value)
            stamp(p, cn, -value)
            stamp(q, cp, -value)
            stamp(q, cn, value)

        elif c.kind == "F":

            control = c.control[0]

            if control not in branch_index:
                raise ValueError(
                    f"{c.name}: Invalid control branch"
                )

            k = branch_index[control]

            stamp(p, k, value)
            stamp(q, k, -value)

    # Exact matrix solution

    try:
        x = A.inv() * z

    except sp.matrices.exceptions.NonInvertibleMatrixError:
        raise ValueError(
            "Circuit has no unique solution. Check "
            "floating nodes, redundant voltage sources "
            "or conflicting source constraints."
        )

    x = x.applyfunc(sp.simplify)

    voltages = {"0": sp.Integer(0)}

    for name, index in node_index.items():
        voltages[name] = x[index]

    currents = {}
    powers = {}
    branch_voltages = {}

    kcl = {
        name: sp.Integer(0)
        for name in voltages
    }

    stored_energy = {}

    # Recover branch quantities

    for c in components:

        voltage = (
            voltages[c.positive]
            - voltages[c.negative]
        )

        if c.kind == "R":
            current = voltage / c.value

        elif c.kind == "C":
            current = sp.S.Zero

        elif c.kind == "I":
            current = c.value

        elif c.kind in ("V", "E", "H", "L"):
            current = x[branch_index[c.name]]

        elif c.kind == "G":
            cp, cn = c.control

            current = c.value * (
                voltages[cp] - voltages[cn]
            )

        elif c.kind == "F":
            current = c.value * x[
                branch_index[c.control[0]]
            ]

        current = sp.simplify(current)

        currents[c.name] = current
        branch_voltages[c.name] = voltage

        # Passive sign convention

        powers[c.name] = sp.simplify(
            voltage * current
        )

        if c.kind == "C":

            stored_energy[c.name] = sp.simplify(
                c.value * voltage**2 / 2
            )

        elif c.kind == "L":

            stored_energy[c.name] = sp.simplify(
                c.value * current**2 / 2
            )

        kcl[c.positive] += current
        kcl[c.negative] -= current

    return {
        "components": components,
        "nodes": nodes,
        "voltage_branches": voltage_branches,
        "A": A,
        "z": z,
        "x": x,
        "voltages": voltages,
        "currents": currents,
        "branch_voltages": branch_voltages,
        "powers": powers,

        "stored_energy": stored_energy,

        "total_stored_energy": sp.simplify(
            sum(stored_energy.values(), sp.S.Zero)
        ),
        "kcl": {
            k: sp.simplify(v)
            for k, v in kcl.items()
        },
        "power_balance": sp.simplify(
            sum(powers.values())
        )
    }


def tests():

    # Voltage divider

    a = solve_dc("""
    V1 a 0 12
    R1 a b 2k
    R2 b 0 4k
    """)

    assert a["voltages"]["b"] == 8
    assert a["currents"]["R1"] == sp.Rational(1, 500)

    # Two-source network

    b = solve_dc("""
    V1 a 0 12
    V2 b 0 6
    R1 a n1 2
    R2 n1 b 4
    R3 n1 0 6
    """)

    assert b["voltages"]["n1"] == sp.Rational(90, 11)

    # Current source

    c = solve_dc("""
    I1 0 a 2m
    R1 a 0 2k
    """)

    assert c["voltages"]["a"] == 4

    # Voltage-controlled voltage source

    d = solve_dc("""
    V1 a 0 2
    E1 b 0 a 0 5
    R1 b 0 1k
    """)

    assert d["voltages"]["b"] == 10

    # Voltage-controlled current source

    e = solve_dc("""
    V1 a 0 2
    G1 0 b a 0 1m
    R1 b 0 1k
    """)

    assert e["voltages"]["b"] == 2

    # Current-controlled current source

    f = solve_dc("""
    V1 a 0 2
    R1 a 0 1k
    F1 b 0 V1 2
    R2 b 0 1k
    """)

    assert f["voltages"]["b"] == 4

    # Current-controlled voltage source

    g = solve_dc("""
    V1 a 0 2
    R1 a 0 1k
    H1 b 0 V1 1000
    R2 b 0 1k
    """)

    assert g["voltages"]["b"] == -2

    for result in [a, b, c, d, e, f, g]:

        assert result["power_balance"] == 0

        assert all(
            value == 0
            for value in result["kcl"].values()
        )

        assert result["A"] * result["x"] == result["z"]

    try:
        solve_dc("R1 a b 10\nR2 c 0 20")
    except ValueError:
        pass
    else:
        raise AssertionError("Floating circuit accepted")

    print("ALL EIGHT MNA TEST CASES PASSED")
    print("KCL AND POWER BALANCE VERIFIED")


if __name__ == "__main__":
    tests()


# STAGE05_1_REACTIVE_DC
