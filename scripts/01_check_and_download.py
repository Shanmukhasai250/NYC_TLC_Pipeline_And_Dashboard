import os
import sys
import urllib.request
import urllib.error

BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"
LOOKUP_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"

RAW_DIR = os.getenv("RAW_DIR", os.path.join("data", "raw"))


def url_exists(url: str) -> bool:
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status == 200
    except urllib.error.HTTPError:
        return False


def download_file(url: str, dest: str) -> None:
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        print(f"Already exists, skipping: {dest}")
        return
    print(f"Downloading {url} -> {dest} ...")
    urllib.request.urlretrieve(url, dest)
    size_mb = os.path.getsize(dest) / (1024 * 1024)
    print(f"Saved {dest} ({size_mb:.2f} MB)")


def main() -> None:
    year_month = sys.argv[1] if len(sys.argv) > 1 else "2025-01"
    os.makedirs(RAW_DIR, exist_ok=True)

    lookup_dest = os.path.join(RAW_DIR, "taxi_zone_lookup.csv")
    download_file(LOOKUP_URL, lookup_dest)

    parquet_name = f"yellow_tripdata_{year_month}.parquet"
    parquet_url = f"{BASE_URL}/{parquet_name}"
    parquet_dest = os.path.join(RAW_DIR, parquet_name)

    if not url_exists(parquet_url):
        print(f"NOT_AVAILABLE: {parquet_name} is not published yet on NYC TLC.")
        sys.exit(0)

    download_file(parquet_url, parquet_dest)
    print(f"READY: {parquet_dest}")


if __name__ == "__main__":
    main()
