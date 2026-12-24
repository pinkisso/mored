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
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/vnd.apple.mpegurl, application/x-mpegURL, */*",
}

TIMEOUT = 30


def generate_playlist(name, channel_id):
    output_file = BASE_DIR / f"{name}.m3u8"
    url = BASE_URL.format(channel_id)

    try:
        with requests.get(
            url,
            headers=HEADERS,
            allow_redirects=True,
            timeout=TIMEOUT,
            stream=True,
        ) as response:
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

            # Write atomically so an interrupted run cannot leave a
            # partially written playlist.
            temp_file = output_file.with_suffix(".m3u8.tmp")
            temp_file.write_text(playlist, encoding="utf-8")
            temp_file.replace(output_file)

        print(f"Generated: {output_file}")
        print(f"M3U8 URL: {final_url}")
        return True

    except requests.RequestException as error:
        print(f"ERROR {name}: HTTP/request error: {error}")
        return False

    except Exception as error:
        print(f"ERROR {name}: {error}")
        return False


def main():
    success = 0
    failed = 0

    print(f"Starting generation for {len(CHANNELS)} streams...")

    for name, channel_id in CHANNELS.items():
        print(f"\nProcessing {name} ({channel_id})...")

        if generate_playlist(name, channel_id):
            success += 1
        else:
            failed += 1
            print(f"Skipping {name}; continuing with the next stream.")

    total = len(CHANNELS)

    print("\n" + "=" * 45)
    print(f"Generated: {success}/{total} playlists.")
    print(f"Failed:    {failed}/{total} playlists.")
    print("=" * 45)

    # Fail the workflow only if every stream failed.
    if success == 0:
        print("ERROR: No playlists were generated.")
        sys.exit(1)

    print("At least one playlist was generated. Workflow can succeed.")
    sys.exit(0)


if __name__ == "__main__":
    main()
