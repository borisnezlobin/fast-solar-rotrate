import drms
import os
import datetime
import threading
from harps_of_interest import HARPS, get_all_harp_nums

jsoc_email = os.environ.get('JSOC_EMAIL')
print(f"Using JSOC_EMAIL: {jsoc_email}")
client = drms.Client()

sharp_keys = ["HARPNUM", "DATE-OBS", "OMEGA_DT", "LAT_MIN", "LAT_MAX", "LONDT_MIN", "LONDT_MAX", "CRVAL2"]

builtinprint = print

CRVAL_TO_ROTRATE = {}
LATITUDE_TO_ROTRATE = {}

update_lock = threading.Lock()
semaphore = threading.Semaphore(10)

def thread_wrapper(func):
    def wrapper(*args, **kwargs):
        with semaphore:
            # todo: quit if keyboard interrupt
            return func(*args, **kwargs)
    return wrapper

def extend_rotrate_with_harp(harpnum: int):
    def log(msg):
        now = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        space = '  ' if harpnum < 1_000 else ' ' if harpnum < 10_000 else ''
        builtinprint(f"({now}) [{harpnum}]{space} / {msg}")
    print = log

    series = 'hmi.sharp_cea_720s'
    qstr = f'{series}[{harpnum}]'

    print(f"Querying series {series}...")
    try:
        headers = client.query(qstr, key=sharp_keys)
    except KeyboardInterrupt:
        print(f"Interrupted by user while querying HARP {harpnum}.")
        return None
    except Exception as e:
        print(f"Error querying HARP {harpnum}: {e}")
        return None

    if headers.empty:
        print(f"No data found for HARP :(.")
        return None
    print(f"Found {len(headers)} records.")

    headers = headers[sharp_keys]

    crval_latitude = headers.iloc[0]['CRVAL2']

    # calculate the midpoint latitude and the maximum latitude difference
    # which is my approach to find the best representative latitude for the HARP
    # I think JSOC is actually special for doing whatever they do; it seems they round their CRVAL2??
    lat_mid = (headers['LAT_MIN'] + headers['LAT_MAX']) / 2
    lat_diff = headers['LAT_MAX'] - headers['LAT_MIN']
    idx_max_diff = lat_diff.idxmax()
    max_diff_latitude = lat_mid.loc[idx_max_diff]
    rot_rate = headers['OMEGA_DT'][0]

    print(f'Rotation rate: {rot_rate} degrees/day')
    print(f"\t{crval_latitude} — CRVAL2 latitude")
    print(f"\t{max_diff_latitude} — Midpoint latitude at max difference")
    print(f"\t\tdifference: {abs(crval_latitude - max_diff_latitude)}\n")

    with update_lock:
        if crval_latitude not in CRVAL_TO_ROTRATE:
            CRVAL_TO_ROTRATE[crval_latitude] = [rot_rate]
        else:
            CRVAL_TO_ROTRATE[crval_latitude].append(rot_rate)

        if max_diff_latitude not in LATITUDE_TO_ROTRATE:
            LATITUDE_TO_ROTRATE[max_diff_latitude] = [rot_rate]
        else:
            LATITUDE_TO_ROTRATE[max_diff_latitude].append(rot_rate)

    return None

import time

if __name__ == "__main__":
    debug = False
    harps_to_query = HARPS if debug else None
    if harps_to_query is None:
        harps_to_query = get_all_harp_nums()
    print(f"Found {len(harps_to_query)} HARP numbers to query.")

    print("Starting to query HARP numbers...")
    threads = []
    max_threads = 10
    extend_rotrate_with_harp_wrapped = thread_wrapper(extend_rotrate_with_harp)
    start_time = time.time()
    try:
        for harp in harps_to_query:
            t = threading.Thread(target=extend_rotrate_with_harp_wrapped, args=(harp,))
            t.start()
            threads.append(t)

        for t in threads:
            t.join()
    except KeyboardInterrupt:
        print("Interrupted by user, stopping threads...")

    elapsed = time.time() - start_time
    print(f"All extensions completed in {elapsed:.2f} seconds.")

    print("CRVAL_TO_ROTRATE:")
    for crval, rates in CRVAL_TO_ROTRATE.items():
        print(f"{crval}: {rates}")
    print("\nLATITUDE_TO_ROTRATE:")
    for lat, rates in LATITUDE_TO_ROTRATE.items():
        print(f"{lat}: {rates}")

    # write both dictionaries to pickle files
    import pickle
    with open('crval_to_rotrate.pkl', 'wb') as f:
        pickle.dump(CRVAL_TO_ROTRATE, f)
    with open('latitude_to_rotrate.pkl', 'wb') as f:
        pickle.dump(LATITUDE_TO_ROTRATE, f)

    print("Dictionaries saved to 'crval_to_rotrate.pkl' and 'latitude_to_rotrate.pkl'.")
    print("Done.")