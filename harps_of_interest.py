HARPS = [
    8640,
    377,  # HARP of 11158
    2360, # random one found in some article of literature
    5296, # connection refused...
    354,  # 3-digit
]

HARP_AND_NOAA_TXT_URL = "http://jsoc.stanford.edu/doc/data/hmi/harpnum_to_noaa/all_harps_with_noaa_ars.txt"

def get_all_harp_nums():
    import requests
    response = requests.get(HARP_AND_NOAA_TXT_URL)
    if response.status_code != 200:
        raise Exception(f"Failed to fetch HARP numbers: {response.status_code}")
    lines = response.text.splitlines()
    harps = []
    for line in lines:
        if line.strip() and not line.startswith('#'):
            parts = line.split()
            if len(parts) > 0:
                try:
                    harp_num = int(parts[0])
                    harps.append(harp_num)
                except ValueError:
                    continue

    return harps