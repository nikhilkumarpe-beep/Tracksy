"""Launch the local Tracksy demo from any working directory."""
import argparse
import asyncio
import os
from pathlib import Path
import threading
import time
from urllib.request import urlopen
import webbrowser


def open_when_ready(url):
    for _ in range(100):
        try:
            with urlopen(url, timeout=1) as response:
                if response.status == 200:
                    webbrowser.open(url)
                    return
        except OSError:
            pass
        time.sleep(0.2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    options = parser.parse_args()
    os.chdir(Path(__file__).resolve().parent)
    import uvicorn
    from app.main import app
    from app.seed import seed_data

    asyncio.run(seed_data())
    url = f"http://127.0.0.1:{options.port}/login"
    print(f"Starting Tracksy at {url}. Keep this terminal open.", flush=True)
    if not options.no_browser:
        threading.Thread(target=open_when_ready, args=(url,), daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=options.port)


if __name__ == "__main__":
    main()
