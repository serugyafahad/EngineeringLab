
import control as ct
import matplotlib.pyplot as plt
import numpy as np

# Transfer function coefficients
num = [100]
den = [1, 10, 100]

H = ct.tf(num, den)

print(H)

omega = np.logspace(-1, 3, 1000)

ct.bode_plot(H, omega=omega, dB=True, deg=True)

plt.show()
