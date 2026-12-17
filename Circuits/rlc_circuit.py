
import schemdraw
import schemdraw.elements as elm

with schemdraw.Drawing() as d:

    d.config(unit=3, fontsize=14)

    elm.SourceSin().up().label('10 V AC')

    elm.Resistor().right().label('R = 100 Ω')

    elm.Inductor().right().label('L = 50 mH')

    elm.Capacitor().down().label('C = 10 μF')

    elm.Line().left().length(6)

    elm.Ground()

    d.save('RLC_Circuit.svg')
