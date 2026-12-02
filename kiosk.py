import subprocess
import time
import urllib.request

URL = "http://127.0.0.1:5000"

CHROMIUM = [
    "chromium",
    "--kiosk",
    "--noerrdialogs",
    "--disable-infobars",
    "--no-first-run",
    "--disable-gpu",  # GPU drawing gave a white screen on the Pi
    "--hide-crash-restore-bubble",  # no "restore pages?" after a crash
    "--disable-pinch",  # no zooming on the touch screen
    "--overscroll-history-navigation=0",  # no swipe back
    URL + "/display",
]


def wait_for_app():
    while True:
        try:
            urllib.request.urlopen(URL + "/login", timeout=2)
            return
        except OSError:
            time.sleep(2)


# chromium closed or crashed: start it again, so nobody gets to the desktop
while True:
    wait_for_app()
    subprocess.run(CHROMIUM)
    time.sleep(2)
