"""Command-line entry point: parses options, then serves the UI at http://127.0.0.1:<port>/."""

import argparse
import asyncio
import logging
import socket
import warnings
import webbrowser
from typing import List, Optional

from locsim import APP_NAME, __version__


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="locsim",
        description="Free, local GPS location simulator for iPhone and Android (development and testing).",
    )
    parser.add_argument("--port", type=int, default=8765, help="port for the web UI (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="don't open the UI in a browser")
    parser.add_argument(
        "--platform", choices=("all", "ios", "android"), default="all", help="which devices to look for"
    )
    parser.add_argument("--adb", metavar="PATH", help="path to adb, if it isn't on PATH or in the Android SDK")
    parser.add_argument("--demo", action="store_true", help="use fake devices (try the UI without a phone)")
    parser.add_argument("--debug", action="store_true", help="verbose logs, including pymobiledevice3")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    return parser.parse_args(argv)


def free_port(preferred: int) -> int:
    """The preferred port, or the next free one after it."""
    for port in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit(f"No free port between {preferred} and {preferred + 19}; pass --port.")


def main(argv: Optional[List[str]] = None) -> None:
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.WARNING,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )
    logging.getLogger("locsim").setLevel(logging.DEBUG if args.debug else logging.INFO)
    # macOS's bundled Python links LibreSSL, which makes urllib3 warn on import. Harmless here.
    warnings.filterwarnings("ignore", message="urllib3 v2 only supports OpenSSL")

    # Imported after the warning filter: these pull in pymobiledevice3 and its dependencies.
    import uvicorn

    from locsim.platforms import ALL, load_platforms
    from locsim.server import create_app
    from locsim.service import LocationService

    only = ALL if args.platform == "all" else (args.platform,)
    service = LocationService(load_platforms(demo=args.demo, only=only, adb_path=args.adb))
    port = free_port(args.port)
    url = f"http://127.0.0.1:{port}/"

    def on_ready() -> None:
        mode = " (demo mode, fake devices)" if args.demo else ""
        print(f"\n  {APP_NAME} {__version__}{mode} is running at {url}", flush=True)
        print("  Press Ctrl+C to quit. Quitting restores the real location.\n", flush=True)
        if not args.no_browser:
            asyncio.get_running_loop().call_later(0.3, webbrowser.open, url)

    app = create_app(service, port, on_ready)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="debug" if args.debug else "warning")


if __name__ == "__main__":
    main()
