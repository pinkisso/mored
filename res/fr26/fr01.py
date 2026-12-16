import re
import requests
from pathlib import Path
from urllib.parse import urljoin, urlparse

# --------------------------------------------------
# Configuration
# --------------------------------------------------

OUTPUT_DIR = Path(__file__).resolve().parent

BASE_ENDPOINT = "https://tvradiozap.eu/tools/ft-m3u8.php/"

CHANNELS = [
    "sport",
    "series",
    "docs",
    "lcp",
    "franceinfo",
    "france2",
    "france3",
    "france4",
    "france5",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "application/vnd.apple.mpegurl, "
        "application/x-mpegURL, */*"
    ),
    "Referer": "https://tvradiozap.eu/",
    "Connection": "keep-alive",
}

TIMEOUT = 30

session = requests.Session()
session.headers.update(HEADERS)


# --------------------------------------------------
# Extract master playlist URL
# --------------------------------------------------

def get_master_url(channel):

    endpoint = BASE_ENDPOINT + channel + ".m3u8"

    response = session.get(endpoint, timeout=TIMEOUT)
    response.raise_for_status()

    # Find the returned M3U8 URL
    match = re.search(
        r'https?://[^\s"\'<>]+\.m3u8(?:\?[^\s"\'<>]*)?',
        response.text
    )

    if not match:
        raise ValueError(
            f"No M3U8 URL found for {channel}: "
            f"{response.text[:200]}"
        )

    return match.group(0)


# --------------------------------------------------
# Download and process master playlist
# --------------------------------------------------

def generate_playlist(channel):

    print(f"\nProcessing: {channel}")

    # Step 1: Get dynamic master URL
    master_url = get_master_url(channel)

    print(f"Master URL: {master_url}")

    # Step 2: Download master playlist
    response = session.get(master_url, timeout=TIMEOUT)
    response.raise_for_status()

    content = response.text.lstrip("\ufeff").strip()

    if not content.startswith("#EXTM3U"):
        raise ValueError(
            f"Invalid M3U8 master playlist for {channel}"
        )

    # Step 3: Extract BASE URL
    base_url = master_url.rsplit("/", 1)[0] + "/"

    print(f"BASE URL: {base_url}")

    # Step 4: Convert relative references into absolute URLs

    output_lines = []

    for line in content.splitlines():

        line = line.strip()

        if not line:
            continue

        # Rewrite URI="..." attributes (audio/subtitles)
        if "URI=" in line:

            def replace_uri(match):
                uri = match.group(1)

                if uri.startswith(("http://", "https://", "data:")):
                    return f'URI="{uri}"'

                absolute_uri = urljoin(base_url, uri)

                return f'URI="{absolute_uri}"'

            line = re.sub(
                r'URI="([^"]+)"',
                replace_uri,
                line
            )

        # Rewrite video variant playlist references
        elif not line.startswith("#"):

            if not line.startswith(("http://", "https://")):
                line = urljoin(base_url, line)

        output_lines.append(line)

    # Step 5: Save output
    output_content = "\n".join(output_lines) + "\n"

    output_file = OUTPUT_DIR / f"{channel}.m3u8"

    output_file.write_text(
        output_content,
        encoding="utf-8"
    )

    print(f"SUCCESS: {output_file}")
    print(f"Generated: {len(output_lines)} lines")

    return True


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    success = 0
    failed = 0

    print("=" * 50)
    print("FRANCE TV M3U8 GENERATOR")
    print("=" * 50)

    for channel in CHANNELS:

        try:
            if generate_playlist(channel):
                success += 1

        except Exception as error:
            failed += 1
            print(f"ERROR [{channel}]: {error}")

    print("\n" + "=" * 50)
    print(f"SUCCESS: {success}/{len(CHANNELS)}")
    print(f"FAILED:  {failed}/{len(CHANNELS)}")
    print("=" * 50)


if __name__ == "__main__":
    main()
