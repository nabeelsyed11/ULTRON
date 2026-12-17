"""Standalone native Windows WebView2 window for Ultron HUD (no browser)."""

from __future__ import annotations

import sys


def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173/ultron"
    import webview

    webview.create_window(
        "Ultron",
        url,
        width=1280,
        height=820,
        min_size=(900, 620),
        background_color="#06070a",
    )
    webview.start(gui="edgechromium")


if __name__ == "__main__":
    main()
