import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import requests

PAGE_URL = "https://www.nrj.fr/nrj-hits"
BASE_URL = "https://nrjhits.nrjaudio.fm/hls/live/2122694/nrjhits/"
MASTER_URL = urljoin(BASE_URL, "playlist.m3u8")
OUTPUT_FILE = Path(__file__).resolve().parent / "nrjhits.m3u8"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": PAGE_URL,
}


def get_live_token(session):
    response = session.get(PAGE_URL, headers=HEADERS, timeout=20)
    response.raise_for_status()

    match = re.search(
        r'data-jwplayer-live-token-value=["\']([^"\']+)["\']',
        response.text,
    )
    if not match:
        raise RuntimeError("NRJ Hits live token was not found on the webpage.")

    return match.group(1)


def get_master_playlist(session, token):
    # The token is supplied as the raw query string, as used by the NRJ player.
    # Keep the token's ~, / and = characters in the raw query string.
    response = session.get(
        MASTER_URL + "?" + token,
        headers=HEADERS,
        timeout=20,
        allow_redirects=True,
    )
    response.raise_for_status()

    content = response.text.lstrip("\ufeff")
    if "#EXTM3U" not in content:
        raise RuntimeError(
            "The NRJ server did not return an M3U8 playlist. "
            f"HTTP {response.status_code}; response starts with: {content[:200]!r}"
        )
    return content, response.url


def build_output(master_text, master_url):
    lines = [line.strip() for line in master_text.splitlines() if line.strip()]

    output = []
    for line in lines:
        if line.startswith("#"):
            output.append(line)
        else:
            # Convert relative variant paths into absolute URLs.
            output.append(urljoin(master_url, line))

    if not any(line.startswith("#EXT-X-STREAM-INF:") for line in output):
        raise RuntimeError(
            "The returned playlist does not contain any #EXT-X-STREAM-INF "
            "variant entries. It may be a media playlist instead of a master playlist."
        )

    return "\n".join(output) + "\n"


def main():
    session = requests.Session()

    try:
        token = get_live_token(session)
        print("NRJ Hits live token retrieved.")

        master_text, final_master_url = get_master_playlist(session, token)
        playlist = build_output(master_text, final_master_url)

        OUTPUT_FILE.write_text(playlist, encoding="utf-8", newline="\n")
        print(f"Generated: {OUTPUT_FILE.resolve()}")
        print(f"Variants: {playlist.count('#EXT-X-STREAM-INF:')}")
    except requests.RequestException as exc:
        print(f"HTTP/network error: {exc}", file=sys.stderr)
        sys.exit(1)
    except (RuntimeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    finally:
        session.close()


if __name__ == "__main__":
    main()
