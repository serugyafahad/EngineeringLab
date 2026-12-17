
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style='whitegrid')

Vs = 5
R = 1000
C = 100e-6

tau = R*C

t = np.linspace(0, 5*tau, 1000)

Vc = Vs*(1 - np.exp(-t/tau))
Ic = (Vs/R)*np.exp(-t/tau)

fig, ax = plt.subplots(2, 1, figsize=(10, 7))

ax[0].plot(t, Vc, color='blue', linewidth=1.5)
ax[0].axhline(Vs, linestyle='--', color='gray')
ax[0].set_title('Capacitor Voltage')
ax[0].set_ylabel('Voltage (V)')
ax[0].set_xlabel('Time (s)')

ax[1].plot(t, Ic*1000, color='red', linewidth=1.5)
ax[1].set_title('Capacitor Current')
ax[1].set_ylabel('Current (mA)')
ax[1].set_xlabel('Time (s)')

print('Time constant:', tau, 'seconds')

plt.tight_layout()
plt.show()
