
import sys
import requests
from urllib.parse import urljoin

# Set NRJ_MASTER_URL as a GitHub Actions secret
import os

MASTER_URL = os.environ.get("NRJ_MASTER_URL")

if not MASTER_URL:
    sys.exit("Missing NRJ_MASTER_URL secret")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/158.0.0.0 Safari/537.36 Edg/158.0.0.0"
    ),
    "Accept": "application/vnd.apple.mpegurl,*/*",
    "Referer": "https://www.nrj.fr/nrj-hits",
    "Origin": "https://www.nrj.fr",
}

try:
    response = requests.get(
        MASTER_URL,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    content = response.text.lstrip("\ufeff")

    if "#EXTM3U" not in content:
        raise RuntimeError("Invalid M3U8 response")

    lines = []

    for line in content.splitlines():
        line = line.strip()

        if not line:
            continue

        if line.startswith("#"):
            lines.append(line)
        else:
            lines.append(urljoin(response.url, line))

    if not any(
        line.startswith("#EXT-X-STREAM-INF:")
        for line in lines
    ):
        raise RuntimeError("No master playlist variants found")

    print("\n".join(lines))

except Exception as exc:
    print(f"NRJ error: {exc}", file=sys.stderr)
    sys.exit(1)
