import requests
from pathlib import Path
from urllib.parse import urljoin
import re
import sys

BASE_DIR = Path(__file__).resolve().parent

CHANNELS = {
    "id1": "UCSEPDL0riu03eZj92asZ09A",
    "id2": "UCjSg0PDVShgNIfEC8FEdXzA",
}

BASE_URL = "https://tvradiozap.eu/tools/cof-m3u8.php/yt/{}.m3u8"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}


def get_stream_url(channel_id):
    url = BASE_URL.format(channel_id)

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30,
        allow_redirects=True
    )
    response.raise_for_status()

    content = response.text.strip()

    # Extract the first stream URL from an M3U8 response.
    for line in content.splitlines():
        line = line.strip()

        if line.startswith("http://") or line.startswith("https://"):
            return urljoin(response.url, line)

    # Handle a plain URL response.
    if content.startswith(("http://", "https://")):
        return content.splitlines()[0].strip()

    # Handle a URL embedded in a text or HTML response.
    match = re.search(r'https?://[^\s"\'<>]+', content)

    if match:
        return match.group(0).rstrip("),;")

    # Handle an HTTP redirect.
    if response.url != url:
        return response.url

    raise ValueError(f"No stream URL found for {channel_id}")


def generate_playlist(name, channel_id):
    output_file = BASE_DIR / f"{name}.m3u8"

    try:
        stream_url = get_stream_url(channel_id)

        playlist = (
            "#EXTM3U\n"
            "#EXT-X-STREAM-INF:BANDWIDTH=1\n"
            f"{stream_url}\n"
        )

        output_file.write_text(playlist, encoding="utf-8")

        print(f"Successfully generated: {output_file}")
        return True

    except Exception as error:
        print(f"ERROR generating {name}: {error}")
        return False


def main():
    success = 0

    for name, channel_id in CHANNELS.items():
        if generate_playlist(name, channel_id):
            success += 1

    print(f"\nGenerated {success}/{len(CHANNELS)} playlists.")

    if success != len(CHANNELS):
        sys.exit(1)


if __name__ == "__main__":
    main()
