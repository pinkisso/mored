import re
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urlparse, parse_qs

PAGE_URL = "https://tvradiozap.eu/index.php/f/3/r/nrj/ty/tv"

OUTPUT_FILE = "nrjhits.m3u8"

STREAM_BASE = (
    "https://nrjhits.nrjaudio.fm/hls/live/2122694/nrjhits/"
)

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
        self.stream_url = None

    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if tag == "tr":
            self.in_target = (
                attrs.get("data-tv") == "513"
                and attrs.get("data-idx") == "1394"
            )

        elif tag == "a" and self.in_target:

            href = attrs.get("href", "")

            if STREAM_BASE in href:
                query = parse_qs(urlparse(href).query)

                # Accept the tokenized URL only
                if "hdnts" in query or "hdntl" in query:
                    self.stream_url = href

    def handle_endtag(self, tag):

        if tag == "tr":
            self.in_target = False


def get_nrj_stream():

    print("Fetching TVRadioZap page...")

    request = urllib.request.Request(
        PAGE_URL,
        headers=HEADERS
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8", errors="replace")

    parser = NRJParser()
    parser.feed(html)

    if not parser.stream_url:
        raise RuntimeError(
            "Tokenized NRJ Hits URL not found "
            "(data-tv=513, data-idx=1394)."
        )

    return parser.stream_url


def generate_playlist(stream_url):

    playlist = f"""#EXTM3U
#EXT-X-VERSION:6
#EXT-X-INDEPENDENT-SEGMENTS
#EXT-X-STREAM-INF:BANDWIDTH=4810000,AVERAGE-BANDWIDTH=4810000,CODECS="avc1.4D4028,mp4a.40.2",RESOLUTION=1920x1080,FRAME-RATE=25.000,STABLE-VARIANT-ID="1"
{stream_url}
"""

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        file.write(playlist)

    print(f"Successfully generated {OUTPUT_FILE}")
    print("Tokenized NRJ Hits URL extracted.")


if __name__ == "__main__":

    try:
        stream_url = get_nrj_stream()
        generate_playlist(stream_url)

    except Exception as error:
        print(f"ERROR: {error}")
        raise
