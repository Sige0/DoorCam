import logging
import os
import threading
import time

BACKLIGHT_DIR = "/sys/class/backlight"
CHECK_SECONDS = 0.5

log = logging.getLogger(__name__)


def _find_backlight():
    """bl_power file of the display, None if there is none (e.g. on the PC)."""
    try:
        names = os.listdir(BACKLIGHT_DIR)
    except FileNotFoundError:
        return None
    if not names:
        return None
    return os.path.join(BACKLIGHT_DIR, names[0], "bl_power")


class Screen:
    """Backlight on with motion or touch, off after some time without.

    Only the light is switched, the display itself keeps running.
    So Chromium keeps drawing and touches still arrive.
    """

    def __init__(self, motion):
        self.motion = motion
        self.off_seconds = float(os.getenv("SCREEN_OFF_SECONDS", "60"))
        self.path = _find_backlight()
        self.is_on = True
        self.last_activity = time.time()
        self.last_error = None
        self.lock = threading.Lock()

    def start(self):
        if self.path is None:
            log.info("No backlight found, screen control disabled")
            return
        threading.Thread(target=self._loop, daemon=True).start()

    def wake(self):
        """Touch on the display: turn on right away and restart the timer."""
        self.last_activity = time.time()
        if self.path and not self.is_on:
            self._switch(True, "touch")

    def _loop(self):
        while True:
            if self.motion.active:
                self.last_activity = time.time()

            idle = time.time() - self.last_activity
            if idle < self.off_seconds and not self.is_on:
                self._switch(True, "motion")
            elif idle >= self.off_seconds and self.is_on:
                self._switch(False, "no activity")
            time.sleep(CHECK_SECONDS)

    def _switch(self, on, reason):
        with self.lock:
            if self.is_on == on:
                return  # other thread was faster

            try:
                with open(self.path, "w") as f:
                    f.write("0" if on else "4")  # 0 = light on, 4 = light off
            except OSError as error:
                # e.g. no permission, see deploy/99-backlight.rules
                if str(error) != self.last_error:
                    log.error("Screen switch failed: %s", error)
                self.last_error = str(error)
                return

            self.last_error = None
            self.is_on = on
            log.info("Screen %s (%s)", "on" if on else "off", reason)


if __name__ == "__main__":
    # quick test: light off for 3 s, then on again (Pi only)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        datefmt="%Y-%m-%d %H:%M:%S")

    class NoMotion:
        active = False

    screen = Screen(NoMotion())
    if screen.path:
        screen._switch(False, "test")
        time.sleep(3)
        screen._switch(True, "test")
    else:
        print("No backlight found")
