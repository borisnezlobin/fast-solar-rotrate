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
with open('latitude_to_rotrate.pkl', 'rb') as f:
    LATITUDE_TO_ROTRATE = pickle.load(f)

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
            terms.append(f"{formatted}x")
        else:
            terms.append(f"{formatted}x^{i}")
    return r" + ".join(terms)

def plot_with_fit(ax, x, y, latitudes, y_theory, color, marker, label, num_degrees):
    n = len(x)
    r = np.corrcoef(x, y)[0, 1] if n > 1 else np.nan
    ax.scatter(x, y, alpha=0.7, color=color, marker=marker, label=f"{label} ($r={r:.3f}$)")
    ax.plot(latitudes, y_theory, 'k-', label='Theoretical', linewidth=2)
    fit_label = None
    popt = None
    if n > 0:
        popt, _ = curve_fit(poly_fit, x, y, [0 for _ in range(num_degrees)], maxfev=10000)
        x_fit = np.linspace(min(x), max(x), 500)
        y_fit = poly_fit(x_fit, *popt)
        fit_label = f"Fit"
        ax.plot(x_fit, y_fit, color='black', linestyle='-', label=fit_label, linewidth=2)
    return popt, r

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
    lat_x, lat_y = flatten_dict(LATITUDE_TO_ROTRATE)
    n_crval = len(crval_x)
    n_lat = len(lat_x)

    both_x = np.concatenate([crval_x, lat_x])
    both_y = np.concatenate([crval_y, lat_y])
    n_both = len(both_x)

    latitudes = np.linspace(-40, 40, 400)
    lat_rad = np.radians(latitudes)
    y_theory = 14.713 - 2.936 * np.sin(lat_rad)**2 - 1.787 * np.sin(lat_rad)**4

    fig = plt.figure(figsize=(21, 11))
    gs = GridSpec(3, 3, height_ratios=[3, 1.2, 0.0], hspace=0.4, wspace=0.3)

    # Use visually distinct colors for points
    colors = ['#1f77b4', '#d62728', '#2ca02c']  # blue, red, green

    # CRVAL2 only
    ax0 = fig.add_subplot(gs[0, 0])
    popt0, r0 = plot_with_fit(ax0, crval_x, crval_y, latitudes, y_theory, colors[0], 'x', f'CRVAL2 Latitudes\n({n_crval} pts)', num_degrees)
    ax0.set_xlabel('Latitude (deg)')
    ax0.set_ylabel('Rotation Rate (degrees/day)')
    ax0.legend()
    ax0.grid(True)

    ax0_resid = fig.add_subplot(gs[1, 0], sharex=ax0)
    plot_residuals(ax0_resid, crval_x, crval_y, popt0, colors[0], 'x', 'CRVAL2')

    # Midpoint only
    ax1 = fig.add_subplot(gs[0, 1])
    popt1, r1 = plot_with_fit(ax1, lat_x, lat_y, latitudes, y_theory, colors[1], 'x', f'Midpoint Latitudes\n({n_lat} pts)', num_degrees)
    ax1.set_xlabel('Latitude (deg)')
    ax1.legend()
    ax1.grid(True)

    ax1_resid = fig.add_subplot(gs[1, 1], sharex=ax1)
    plot_residuals(ax1_resid, lat_x, lat_y, popt1, colors[1], 'x', 'Midpoint')

    # Both
    ax2 = fig.add_subplot(gs[0, 2])
    popt2, r2 = plot_with_fit(ax2, both_x, both_y, latitudes, y_theory, colors[2], 'x', f'Both Datasets\n({n_both} pts)', num_degrees)
    ax2.scatter(crval_x, crval_y, alpha=0.3, color=colors[0], marker='x', label='CRVAL2')
    ax2.scatter(lat_x, lat_y, alpha=0.3, color=colors[1], marker='x', label='Midpoint')
    ax2.set_xlabel('Latitude (deg)')
    ax2.legend()
    ax2.grid(True)

    ax2_resid = fig.add_subplot(gs[1, 2], sharex=ax2)
    plot_residuals(ax2_resid, both_x, both_y, popt2, colors[2], 'x', 'Both')

    plt.tight_layout()

    fig.suptitle(r"Solar Rotation Rate vs Latitude: Data, Model Fits, and Residuals", fontsize=22, y=0.98)

    eqn_text = rf"""
    CRVAL2 fit: $y = {poly_str(popt0)}$
    Midpoint fit: $y = {poly_str(popt1)}$
    Both fit: $y = {poly_str(popt2)}$
    """.strip()
    fig.text(0.28, 0.03, eqn_text, ha='left', va='bottom', fontsize=15, family='serif')

    os.makedirs('plots', exist_ok=True)
    plt.savefig('plots/model_fit.png', dpi=200)
    plt.show()

if __name__ == "__main__":
    visualize_rotrate(3)