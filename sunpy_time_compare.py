import time
import numpy as np
import astropy.units as u
import matplotlib.pyplot as plt
from sunpy.physics.differential_rotation import diff_rot

# quartic output of rotrate_visualize.py's fitting
def polynomial_diff_rotation(x):
    return 13.6 + (-0.00069) * (x**2) + (9.64e-8) * (x**4)

latitudes = np.linspace(-50, 50, 1000)

# sunpy
start_sunpy = time.perf_counter()
sunpy_vals = np.array([diff_rot(1 * u.day, lat * u.deg).value for lat in latitudes])
sunpy_time = time.perf_counter() - start_sunpy

# polynomial
start_custom = time.perf_counter()
custom_vals = np.array([polynomial_diff_rotation(lat) for lat in latitudes])
custom_time = time.perf_counter() - start_custom

# summary statistics + print stuff
diffs = sunpy_vals - custom_vals
mean_diff = np.mean(diffs)
median_diff = np.median(diffs)
max_diff = np.max(diffs)
min_diff = np.min(diffs)
std_diff = np.std(diffs)

print("=== Execution Times ===")
print(f" SunPy:      {sunpy_time:.6f} s")
print(f" Polynomial: {custom_time:.6f} s")
print(f" Speedup:    {sunpy_time/custom_time:.2f}x faster (Polynomial than SunPy)")

print("\n=== Difference Statistics (SunPy - Custom) ===")
print(f" Mean:    {mean_diff:.6f}")
print(f" Median:  {median_diff:.6f}")
print(f" Std Dev: {std_diff:.6f}")
print(f" Min:     {min_diff:.6f}")
print(f" Max:     {max_diff:.6f}")

# plot differences across latitudes
plt.plot(latitudes, diffs)
plt.axhline(0, color="black", linewidth=0.8, linestyle="--")
plt.xlabel("Latitude (deg)")
plt.ylabel("Difference (SunPy - Custom)")
plt.title("Difference Between SunPy and Custom Differential Rotation")
plt.show()