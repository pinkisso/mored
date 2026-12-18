import requests
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent

CHANNELS = {
    "id1": "UCSEPDL0riu03eZj92asZ09A",
    "id2": "UCjSg0PDVShgNIfEC8FEdXzA",
}

BASE_URL = "https://tvradiozap.eu/tools/cof-m3u8.php/yt/{}.m3u8"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/vnd.apple.mpegurl, application/x-mpegURL, */*",
}


def generate_playlist(name, channel_id):
    output_file = BASE_DIR / f"{name}.m3u8"
    url = BASE_URL.format(channel_id)

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            allow_redirects=True,
            timeout=30,
            stream=True
        )

        response.raise_for_status()

        # Get the final redirected M3U8 URL.
        final_url = response.url

        if ".m3u8" not in final_url.lower():
            raise ValueError(f"Final URL is not M3U8: {final_url}")

        playlist = (
            "#EXTM3U\n"
            "#EXT-X-STREAM-INF:BANDWIDTH=1\n"
            f"{final_url}\n"
        )

        output_file.write_text(playlist, encoding="utf-8")

        print(f"Generated: {output_file}")
        print(f"M3U8 URL: {final_url}")

        response.close()
        return True

    except Exception as error:
        print(f"ERROR {name}: {error}")
        return False


def main():
    success = 0

    for name, channel_id in CHANNELS.items():
        if generate_playlist(name, channel_id):
            success += 1

    print(f"Generated {success}/{len(CHANNELS)} playlists.")

    if success != len(CHANNELS):
        sys.exit(1)


if __name__ == "__main__":
    main()
