
import schemdraw
import schemdraw.elements as elm

with schemdraw.Drawing() as d:

    d.config(unit=3, fontsize=14, lw=1.5)

    V = d.add(elm.SourceV().up().label('5 V'))

    d.add(elm.Resistor().right().label('1 kΩ'))

    d.add(elm.Dot().label('Vout'))

    d.add(elm.Capacitor().down().label('100 μF'))

    d.add(elm.Line().left().tox(V.start))

    d.add(elm.Ground())

    d.save('RC_Circuit.svg')
    d.save('RC_Circuit.png')
