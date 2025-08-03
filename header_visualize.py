import drms
import os
import matplotlib.pyplot as plt
from harps_of_interest import HARPS

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 14,
    "axes.titlesize": 18,
    "axes.labelsize": 16,
    "legend.fontsize": 13,
    "xtick.labelsize": 13,
    "ytick.labelsize": 13,
})

jsoc_email = os.environ.get('JSOC_EMAIL')
print(f"Using JSOC_EMAIL: {jsoc_email}")
client = drms.Client()

PLOT_SAVE_DIR = os.environ.get('PLOT_SAVE_DIR', './plots/headers')
if not os.path.exists(PLOT_SAVE_DIR):
    os.makedirs(PLOT_SAVE_DIR)

DOT_SIZE = 0.5
sharp_keys = ["HARPNUM", "DATE-OBS", "OMEGA_DT", "LAT_MIN", "LAT_MAX", "LONDT_MIN", "LONDT_MAX", "CRVAL2"]

def plot_headers_for_harp(harpnum: int):
    series = 'hmi.sharp_cea_720s'
    qstr = f'{series}[{harpnum}]'
    print(f"Querying series {series} for HARP number {harpnum}...")
    headers = client.query(qstr, key=sharp_keys)
    print(f"Found {len(headers)} records for HARP number {harpnum} in series {series}.")
    if headers.empty:
        print(f"No data found for HARP number {harpnum} in series {series}.")
        return None
    headers = headers[sharp_keys]
    lat_mid = (headers['LAT_MIN'] + headers['LAT_MAX']) / 2
    lat_diff = headers['LAT_MAX'] - headers['LAT_MIN']
    idx_max_diff = lat_diff.idxmax()
    mid_at_max_diff = lat_mid.loc[idx_max_diff]
    avg_mid = lat_mid.median()
    crval2 = headers['CRVAL2'][0]
    rot_rate = headers['OMEGA_DT'][0]

    fig, ax = plt.subplots(figsize=(12, 7))

    ax.fill_between(
        headers.index, headers['LAT_MIN'], headers['LAT_MAX'],
        color='#ffbb78', alpha=0.25, label='Latitude Range'
    )
    ax.plot(
        headers.index, lat_mid,
        color='#d62728', marker='s', markersize=DOT_SIZE, linestyle='-', linewidth=2, label='Midpoint Latitude'
    )
    ax.axhline(
        mid_at_max_diff, color='#2ca02c', linestyle='--', linewidth=2, label='Midpoint at Max Diff'
    )
    ax.axhline(
        avg_mid, color='#9467bd', linestyle=':', linewidth=2, label='Median Midpoint'
    )
    ax.axhline(
        crval2, color='#ff7f0e', linestyle='--', linewidth=2, label='Given Latitude'
    )

    x_text = headers.index[-1] + 1 if len(headers.index) > 0 else 1
    ax.text(x_text, mid_at_max_diff, f"{mid_at_max_diff:.2f}", color='#2ca02c', va='center', fontsize=13)
    ax.text(x_text, avg_mid, f'{avg_mid:.2f}', color='#9467bd', va='center', fontsize=13)
    ax.text(x_text, crval2, f"{crval2:.2f}", color='#ff7f0e', va='center', fontsize=13)

    # Place rotation rate text in upper left, legend in lower left
    ax.text(0.01, 0.98, f"Rotation Rate: {rot_rate:.2f} deg/day", color='#1f77b4',
            fontsize=15, fontweight='bold', transform=ax.transAxes, va='top', ha='left',
            bbox=dict(facecolor='white', alpha=0.7, edgecolor='none'))

    ax.set_xlabel("Frame Index")
    ax.set_ylabel("Latitude (deg)", color='#d62728')
    ax.tick_params(axis='y', labelcolor='#d62728')
    ax.set_title(f"Latitude Range for HARP {harpnum}", pad=15)
    ax.grid(True, which='both', axis='both', linestyle=':', alpha=0.5)

    ax.legend(loc='lower left', frameon=True, fancybox=True, framealpha=0.9)

    fig.tight_layout(pad=2)
    plt.savefig(os.path.join(PLOT_SAVE_DIR, f'{harpnum}_headers.png'), dpi=300)
    plt.show()
    return None

for harp in HARPS:
    plot_headers_for_harp(harp)