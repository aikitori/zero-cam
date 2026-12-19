#!/usr/bin/env python3
"""
Toggle switch to start and shut down the Pi.

Wiring: toggle switch between GPIO3 (physical pin 5) and GND (pin 6).
"On" closes the contact, "off" opens it. No resistor needed (GPIO3 has a
pull-up on the board).

- Off -> on: the switch pulls GPIO3 to GND, which wakes a halted Pi
  (done by the firmware, no software involved).
- On -> off: this script shuts the Pi down cleanly. A running display refresh
  is finished first (cutting it short can leave the e-paper in a bad state).

Runs as a systemd service (as root), set up by install.sh.
"""

import fcntl
import subprocess
import time
from signal import pause

from gpiozero import Button

SWITCH_GPIO = 3
# held by zerocam.Display while the display refreshes
DISPLAY_LOCK = "/tmp/zero-cam-display.lock"
# longest wait for a running refresh (a refresh takes about 20 s)
LOCK_TIMEOUT = 120

switch = Button(SWITCH_GPIO, pull_up=True, bounce_time=0.2)


def wait_for_display():
    """Take the display lock so no refresh is running or starts afterwards.

    Returns the open lock file (keep it open until the power is off) or None.
    The file is opened without creating it: root may not open a file of
    another user in /tmp with O_CREAT (fs.protected_regular). If it does not
    exist, the display has not been used since boot."""
    try:
        lock = open(DISPLAY_LOCK)
    except OSError:
        return None
    deadline = time.time() + LOCK_TIMEOUT
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return lock
        except BlockingIOError:
            if time.time() > deadline:
                print("Display still busy, shutting down anyway")
                return lock
            time.sleep(1)


def switched_off():
    # Flipping the switch on can bounce; only act if it stays off.
    time.sleep(1)
    if switch.is_pressed:
        return
    print("Switch off -> waiting for the display, then shutting down...")
    lock = wait_for_display()  # noqa: F841 (held until the power is off)
    subprocess.run(["systemctl", "poweroff"])


switch.when_released = switched_off

print(f"Waiting for switch (GPIO{SWITCH_GPIO})...")
pause()
