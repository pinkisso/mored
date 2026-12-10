
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import requests

PAGE_URL = "https://www.nrj.fr/nrj-hits"
BASE_URL = "https://nrjhits.nrjaudio.fm/hls/live/2122694/nrjhits/"
MASTER_URL = urljoin(BASE_URL, "playlist.m3u8")

OUTPUT_FILE = Path(__file__).resolve().parent / "nrjhits.m3u8"

# Browser identification
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/158.0.0.0 Safari/537.36 Edg/158.0.0.0"
)

# Common browser headers
COMMON_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
    "Sec-CH-UA": '"Chromium";v="158", "Microsoft Edge";v="158", "Not_A Brand";v="99"',
    "Sec-CH-UA-Mobile": "?0",
    "Sec-CH-UA-Platform": '"Windows"',
}

# Page navigation headers
PAGE_HEADERS = {
    **COMMON_HEADERS,
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;"
        "q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8"
    ),
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-User": "?1",
    "Sec-Fetch-Dest": "document",
}

# HLS playlist request headers
PLAYLIST_HEADERS = {
    **COMMON_HEADERS,
    "Accept": (
        "application/vnd.apple.mpegurl,"
        "application/x-mpegURL,*/*"
    ),
    "Referer": PAGE_URL,
    "Origin": "https://www.nrj.fr",
    "Sec-Fetch-Site": "cross-site",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
}


def check_response(response, description):
    if response.status_code == 403:
        raise RuntimeError(
            f"HTTP 403 Forbidden ({description}). "
            "The server/CDN may be rejecting the request. "
            f"Response: {response.text[:300]!r}"
        )

    response.raise_for_status()


def get_live_token(session):

    response = session.get(
        PAGE_URL,
        headers=PAGE_HEADERS,
        timeout=30
    )

    check_response(response, "NRJ webpage")

    match = re.search(
        r'data-jwplayer-live-token-value=["\']([^"\']+)["\']',
        response.text
    )

    if not match:
        raise RuntimeError(
            "NRJ Hits live token was not found."
        )

    return match.group(1)


def get_master_playlist(session, token):

    response = session.get(
        MASTER_URL + "?" + token,
        headers=PLAYLIST_HEADERS,
        timeout=30,
        allow_redirects=True
    )

    check_response(response, "HLS playlist")

    content = response.text.lstrip("\ufeff")

    if "#EXTM3U" not in content:
        raise RuntimeError(
            "Invalid M3U8 response: "
            + content[:300]
        )

    return content, response.url


def build_output(master_text, master_url):

    lines = [
        line.strip()
        for line in master_text.splitlines()
        if line.strip()
    ]

    output = []

    for line in lines:

        if line.startswith("#"):
            output.append(line)
        else:
            output.append(urljoin(master_url, line))

    if not any(
        line.startswith("#EXT-X-STREAM-INF:")
        for line in output
    ):
        raise RuntimeError(
            "No stream variants found in master playlist."
        )

    return "\n".join(output) + "\n"


def main():

    session = requests.Session()

    try:

        # Keep cookies between webpage and playlist requests
        session.headers.update(COMMON_HEADERS)

        print("Connecting to NRJ Hits webpage...")

        token = get_live_token(session)

        print("Live token successfully retrieved.")

        print("Requesting HLS master playlist...")

        master_text, final_master_url = get_master_playlist(
            session,
            token
        )

        playlist = build_output(
            master_text,
            final_master_url
        )

        OUTPUT_FILE.write_text(
            playlist,
            encoding="utf-8",
            newline="\n"
        )

        print("--------------------------------")
        print("NRJ Hits playlist generated.")
        print(f"Output: {OUTPUT_FILE}")
        print(
            f"Variants: {playlist.count('#EXT-X-STREAM-INF:')}"
        )
        print("--------------------------------")

    except requests.RequestException as exc:

        print(
            f"HTTP/Network error: {exc}",
            file=sys.stderr
        )
        sys.exit(1)

    except (RuntimeError, OSError) as exc:

        print(
            f"Error: {exc}",
            file=sys.stderr
        )
        sys.exit(1)

    finally:
        session.close()


if __name__ == "__main__":
    main()
