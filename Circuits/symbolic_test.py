
from lcapy import R, L, C

# Series RLC network
network = R(100) + L('L') + C('C')

print("Series RLC impedance:")
network.Z.pprint()

# RC circuit with numerical values
rc = R(1000) + C('1/10000')

print("\nRC circuit impedance:")
rc.Z.pprint()
