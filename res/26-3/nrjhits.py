import re
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urlparse, parse_qs, unquote
from pathlib import Path

PAGE_URL = "https://tvradiozap.eu/index.php/f/3/r/nrj/ty/tv"

OUTPUT_FILE = Path(__file__).resolve().parent / "nrjhits.m3u8"

BASE_URL = "https://nrjhits.nrjaudio.fm/hls/live/2122694/nrjhits/"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}


class NRJParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.in_target = False
        self.token = None

    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if tag == "tr":
            self.in_target = (
                attrs.get("data-tv") == "513"
                and attrs.get("data-idx") == "1394"
            )

        elif tag == "a" and self.in_target:

            href = attrs.get("href", "")

            if BASE_URL in href:
                query = parse_qs(urlparse(href).query)

                if "hdnts" in query:
                    self.token = query["hdnts"][0]

    def handle_endtag(self, tag):

        if tag == "tr":
            self.in_target = False


def get_nrj_token():

    print("Fetching TVRadioZap page...")

    request = urllib.request.Request(
        PAGE_URL,
        headers=HEADERS
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8", errors="replace")

    parser = NRJParser()
    parser.feed(html)

    if not parser.token:
        raise RuntimeError("NRJ Hits hdnts token not found.")

    # Convert the token format to the hdntl format.
    token = unquote(parser.token)

    # Replace the acl value with the required encoded value.
    token = re.sub(
        r"~acl=[^~]*",
        "~acl=%2f*",
        token
    )

    # Add hdntl data parameter.
    token = token.replace(
        "~hmac=",
        "~data=hdntl~hmac="
    )

    return token


def generate_playlist(token):

    variants = [
        {
            "bandwidth": 4810000,
            "codec": "avc1.4D4028",
            "resolution": "1920x1080",
            "id": 1,
        },
        {
            "bandwidth": 2770000,
            "codec": "avc1.4D401F",
            "resolution": "1280x720",
            "id": 2,
        },
        {
            "bandwidth": 1260000,
            "codec": "avc1.4D401E",
            "resolution": "854x480",
            "id": 3,
        },
        {
            "bandwidth": 750000,
            "codec": "avc1.4D401E",
            "resolution": "640x360",
            "id": 4,
        },
    ]

    lines = [
        "#EXTM3U",
        "#EXT-X-VERSION:6",
        "#EXT-X-INDEPENDENT-SEGMENTS",
    ]

    for variant in variants:

        bandwidth = variant["bandwidth"]
        variant_id = variant["id"]

        lines.append(
            f'#EXT-X-STREAM-INF:BANDWIDTH={bandwidth},'
            f'AVERAGE-BANDWIDTH={bandwidth},'
            f'CODECS="{variant["codec"]},mp4a.40.2",'
            f'RESOLUTION={variant["resolution"]},'
            f'FRAME-RATE=25.000,'
            f'STABLE-VARIANT-ID="{variant_id}"'
        )

        lines.append(
            f"{BASE_URL}{token}/{variant_id}_media.m3u8"
        )

    OUTPUT_FILE.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8"
    )

    print(f"Successfully generated: {OUTPUT_FILE}")
    print("Generated 4 NRJ Hits quality variants.")


if __name__ == "__main__":

    try:
        token = get_nrj_token()
        generate_playlist(token)

    except Exception as error:
        print(f"ERROR: {error}")
        raise
