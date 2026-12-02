import logging
import os
import shutil
import subprocess
import threading
import time

CHECK_SECONDS = 0.5

log = logging.getLogger(__name__)


class Screen:
    """Display on with motion or touch, off after some time without."""

    def __init__(self, motion):
        self.motion = motion
        self.off_seconds = float(os.getenv("SCREEN_OFF_SECONDS", "60"))
        self.enabled = shutil.which("wlopm") is not None  # only on the Pi
        self.is_on = True
        self.last_activity = time.time()
        self.last_error = None
        self.lock = threading.Lock()

    def start(self):
        if not self.enabled:
            log.info("wlopm not found, screen control disabled")
            return
        threading.Thread(target=self._loop, daemon=True).start()

    def wake(self):
        """Touch on the display: turn on right away and restart the timer."""
        self.last_activity = time.time()
        if self.enabled and not self.is_on:
            self._switch(True)

    def _loop(self):
        while True:
            if self.motion.active:
                self.last_activity = time.time()

            idle = time.time() - self.last_activity
            if idle < self.off_seconds and not self.is_on:
                self._switch(True)
            elif idle >= self.off_seconds and self.is_on:
                self._switch(False)
            time.sleep(CHECK_SECONDS)

    def _switch(self, on):
        with self.lock:
            if self.is_on == on:
                return  # other thread was faster

            try:
                result = subprocess.run(["wlopm", "--on" if on else "--off", "*"],
                                        capture_output=True, text=True, timeout=5)
                error = result.stderr.strip() if result.returncode != 0 else None
            except (OSError, subprocess.TimeoutExpired) as e:
                error = str(e)

            if error:
                # e.g. desktop not started yet, try again next round
                if error != self.last_error:
                    log.error("Screen switch failed: %s", error)
                self.last_error = error
                return

            self.last_error = None
            self.is_on = on
            log.info("Screen %s", "on" if on else "off")


if __name__ == "__main__":
    # quick test: screen off for 3 s, then on again (Pi only)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        datefmt="%Y-%m-%d %H:%M:%S")

    class NoMotion:
        active = False

    screen = Screen(NoMotion())
    if screen.enabled:
        screen._switch(False)
        time.sleep(3)
        screen._switch(True)
    else:
        print("wlopm not found")
