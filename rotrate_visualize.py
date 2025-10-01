import matplotlib.pyplot as plt
import numpy as np
import pickle
from scipy.optimize import curve_fit
from matplotlib.gridspec import GridSpec
import os

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 14,
    "axes.titlesize": 18,
    "axes.labelsize": 16,
    "legend.fontsize": 13,
    "xtick.labelsize": 13,
    "ytick.labelsize": 13,
    "text.usetex": False
})

with open('crval_to_rotrate.pkl', 'rb') as f:
    CRVAL_TO_ROTRATE = pickle.load(f)

def flatten_dict(d):
    x, y = [], []
    for k, vals in d.items():
        x.extend([k] * len(vals))
        y.extend(vals)
    return np.array(x), np.array(y)

def poly_fit(x, *args):
    return sum(a * x**(i * 2) for i, a in enumerate(args))

def poly_str(coeffs):
    def format_coef(c):
        if abs(c) < 1e-10:
            return None
        mantissa = f"{c:.3g}"
        if "e" in mantissa:
            base, exp = mantissa.split("e")
            exp = int(exp)
            return rf"{base} \times 10^{{{exp}}}"
        return mantissa

    terms = []
    for i, c in enumerate(coeffs):
        formatted = format_coef(c)
        if formatted is None:
            continue
        formatted = f'({formatted})'
        if i == 0:
            terms.append(f"{formatted}")
        elif i == 1:
            terms.append(f"{formatted}x^2")
        else:
            terms.append(f"{formatted}x^{i * 2}")
    return r" + ".join(terms)

def plot_with_fit(ax, x, y, latitudes, y_theory, color, marker, label, num_degrees):
    n = len(x)
    ax.scatter(x, y, alpha=0.7, color=color, marker=marker, label=f"{label}")
    ax.plot(latitudes, y_theory, '--', label='Theoretical', linewidth=2, color='gray')
    popt = None
    r2 = np.nan
    if n > 0:
        popt, _ = curve_fit(poly_fit, x, y, [0 for _ in range(num_degrees)], maxfev=10000)
        x_fit = np.linspace(min(x), max(x), 500)
        y_fit = poly_fit(x_fit, *popt)
        y_pred = poly_fit(x, *popt)
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r2 = 1 - ss_res / ss_tot if ss_tot != 0 else np.nan
        ax.plot(x_fit, y_fit, color='black', linestyle='-', label=f"Fit ($R^2={r2:.3f}$)", linewidth=2)
    return popt, r2

def plot_residuals(ax, x, y, popt, color, marker, label):
    if popt is not None:
        residuals = y - poly_fit(x, *popt)
        ax.scatter(x, residuals, color=color, alpha=0.7, marker=marker)
        ax.axhline(0, color='k', linestyle='-', linewidth=1)
    ax.set_xlabel('Latitude (deg)')
    ax.set_ylabel('Residual')
    ax.set_title(f'Residuals ({label} - Fit)')
    ax.grid(True)

def visualize_rotrate(num_degrees=3):
    crval_x, crval_y = flatten_dict(CRVAL_TO_ROTRATE)
    n_crval = len(crval_x)

    latitudes = np.linspace(-40, 40, 400)
    lat_rad = np.radians(latitudes)
    y_theory = 14.713 - 2.936 * np.sin(lat_rad)**2 - 1.787 * np.sin(lat_rad)**4

    fig = plt.figure(figsize=(7, 9))
    gs = GridSpec(2, 1, height_ratios=[3, 1.2], hspace=0.35, bottom=0.15, top=0.9, left=0.18, right=0.92)

    color = '#1f77b4'

    ax0 = fig.add_subplot(gs[0, 0])
    popt0, r0 = plot_with_fit(ax0, crval_x, crval_y, latitudes, y_theory, color, 'x', f'Latitudes ({n_crval} pts)', num_degrees)
    ax0.set_xlabel('Latitude (deg)')
    ax0.set_ylabel('Rotation Rate (degrees/day)')
    ax0.legend()
    ax0.grid(True)

    ax0_resid = fig.add_subplot(gs[1, 0], sharex=ax0)
    plot_residuals(ax0_resid, crval_x, crval_y, popt0, color, 'x', 'Latitudes')

    plt.tight_layout()
    fig.suptitle(r"Rot. Rate vs Latitude; Theory + Model", fontsize=18, y=0.98)

    eqn_text = rf"Fit: $y = {poly_str(popt0)}$"
    fig.text(0.03, 0.03, eqn_text, ha='left', va='bottom', fontsize=13, family='serif')

    os.makedirs('plots', exist_ok=True)
    plt.savefig('plots/model_fit.png', dpi=200)
    plt.show()

if __name__ == "__main__":
    visualize_rotrate(3)