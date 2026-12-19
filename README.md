# Pi Zero e-Paper Camera

A Raspberry Pi Zero W takes a photo with the Camera Module 3 and shows it in landscape orientation on a 4" color e-Paper display. Photos are taken with a button, at a fixed interval, by a motion sensor or from a small web interface, which also lets you browse all photos. Holding the button or an optional toggle switch shuts the Pi down cleanly.

Inspired by [kaloyaan/reframe](https://github.com/kaloyaan/reframe). Since a Raspberry Pi Zero 2 is currently hard to get due to supply shortages, this version runs on the original Pi Zero W.

## Hardware

| Part | Details |
|---|---|
| Raspberry Pi Zero W (Rev 1.1) | armv6, 512 MB RAM, 2.4 GHz Wi-Fi only |
| Raspberry Pi Camera Module 3 (SC1223) | IMX708, 12 MP, autofocus |
| Zero camera cable | 22-pin (Zero) to 15-pin (camera), **not** included with the camera |
| Waveshare 4inch e-Paper HAT+ (E) | 600×400, E Ink Spectra 6, SPI, connected via 9-pin GH1.25 cable |
| Toggle switch (optional) | start and clean shutdown |
| Push button (optional) | shutter; hold to shut down |
| LED + 330 Ω resistor (optional) | lights up when the camera is ready |
| PIR motion sensor (optional) | e.g. HC-SR501, 3.3 V output |

## Wiring

### e-Paper (9-pin cable → GPIO header)

Go by the labels on the display board, not the cable colors.

| Display | Pi pin (physical) | Function |
|---|---|---|
| VCC | 17 | 3.3 V |
| GND | 20 | GND |
| DIN | 19 | GPIO10 / SPI MOSI |
| CLK | 23 | GPIO11 / SPI SCLK |
| CS | 24 | GPIO8 / SPI CE0 |
| DC | 22 | GPIO25 |
| RST | 11 | GPIO17 |
| BUSY | 18 | GPIO24 |
| PWR | 12 | GPIO18 |

### Toggle switch (optional)

| Switch | Pi pin (physical) |
|---|---|
| Contact 1 | 5 (GPIO3) |
| Contact 2 | 6 (GND) |

"On" must close the contact, "off" open it. Flipping the switch on wakes a shut-down Pi (GPIO3 to GND is handled by the firmware). Flipping it off shuts the Pi down; a running display refresh is finished first. GPIO3 is the I2C clock pin, so leave I2C turned off.

> ⚠️ Do **not** use GPIO17 / pin 11 – that is the display's RST.

### Shutter button (optional)

| Button | Pi pin (physical) |
|---|---|
| Contact 1 | 37 (GPIO26) |
| Contact 2 | 39 (GND) |

No resistor needed (internal pull-up). Another pin can be set in `~/zero-cam.conf` (`button_gpio`).

A short press takes a photo (on release). Holding the button for 5 seconds shuts the Pi down without taking one; the ready LED goes off as confirmation. Change the time with `button_hold_seconds`, `0` turns this off.

### Battery module with a key pad (optional)

Some USB-C charge/boost modules for a single LiPo cell have a key pad `K`. With the one tested here (marked V713), a push button between `K` and battery minus switches the 5 V output:

- **On:** press briefly; the Pi starts as soon as it gets 5 V.
- **Off:** shut the Pi down (hold the shutter button or use the web interface), wait until its green LED is off, then hold the `K` button for about a second.

The module does not turn itself off when the Pi is halted. Holding `K` while the Pi is running cuts the power without a shutdown. Do not connect `K` directly to a GPIO, it may carry the battery voltage (up to 4.2 V).

### Ready LED (optional)

| LED | Pi pin (physical) |
|---|---|
| Anode (long leg), via 330 Ω resistor | 40 (GPIO21) |
| Cathode (short leg) | 39 (GND, shared with the button) |

The LED is on while a new photo would be shown on the display right away: no photo is being taken, no refresh is running or waiting and the minimum interval has passed. It is off during startup and shutdown. Another pin can be set in `~/zero-cam.conf` (`[led]` → `gpio`), an empty value turns it off.

### Motion sensor (optional)

| PIR sensor | Pi pin (physical) |
|---|---|
| VCC | 2 (5 V) |
| OUT | 36 (GPIO16) |
| GND | 34 (GND) |

Off by default: set `motion_gpio = 16` in `~/zero-cam.conf`. The sensor output must be 3.3 V (true for the HC-SR501). At most one photo per display refresh interval is taken.

Pin 1 is the square solder pad at the header corner next to the SD card slot.

## Installation

Starting point: a fresh **Raspberry Pi OS Lite (Trixie, 32-bit)**, flashed with Raspberry Pi Imager. Wi-Fi and SSH are configured directly in the Imager.

```bash
# on the Pi
sudo apt install -y git
git clone https://github.com/aikitori/zero-cam.git
cd zero-cam
./install.sh        # run without sudo
sudo reboot
```

`install.sh` takes care of:
1. System update
2. Enabling SPI (`raspi-config nonint do_spi 0`)
3. Packages via apt (Pillow, NumPy, spidev, gpiozero, RPi.GPIO, rpicam-apps)
4. Downloading and extracting the Waveshare library to `~/4inch_e-Paper_E`
5. Copying the scripts to `~`, creating `~/zero-cam.conf` (only if missing) and setting up the systemd services `switch-shutdown` and `zero-cam`
6. Camera test

Updating later: `git pull && ./install.sh --skip-apt` (copies the scripts and restarts the service, keeps your settings).

## Usage

### Web interface

`http://<pi>.local:8080` (e.g. `http://eink-camera.local:8080`):
- browse all photos, open the original and the dithered version as shown on the display, download originals
- take a photo, clear the display
- send a saved photo to the display, delete photos
- upload photos from a phone or PC (JPEG, PNG, WebP, ...; at most 30 MB), optionally shown on the display right away; they are stored like camera photos, at most 2400 px on the long side
- shut the Pi down (waits for a running display refresh; allowed via `/etc/sudoers.d/zero-cam`, which permits only `systemctl poweroff`)
- set the minimum time between display refreshes (stored in `~/zero-cam-web.conf`, which overrides `~/zero-cam.conf`)

The web interface has no login. Only use it in a trusted network.

### Photo triggers

The service `zero-cam` (web interface + triggers) takes a photo when
- the button is pressed briefly (GPIO26),
- the motion sensor fires (if `motion_gpio` is set),
- the interval has passed (if `interval_minutes` is set, e.g. `60`).

The optional LED shows when the camera is ready for the next photo.

### Command line

```bash
python3 ~/camera_to_epaper.py                      # take a photo and show it
python3 ~/camera_to_epaper.py --clear              # only set the display to white
python3 ~/camera_to_epaper.py --show 2026-10-09_20-04-47   # show a saved photo again
python3 ~/camera_to_epaper.py --force              # do not wait for the refresh interval
```

### What happens with a photo

1. The camera takes a photo (1200×800). It is saved in `~/photos` (`YYYY-MM-DD_HH-MM-SS.jpg`), plus a thumbnail in `~/photos/thumbs`.
2. The photo is center-cropped to 3:2 and scaled to 600×400.
3. Image processing for the 6-color panel: saturation (+20 %; brightness, contrast and an auto contrast are available in the settings but off by default, they blew out faces and, applied per color channel, shifted the colors), then Floyd-Steinberg dithering to the panel colors. The palette uses the colors measured on the real panel (idea from [pimoroni/inky](https://github.com/pimoroni/inky)): `camera_to_epaper.py --color-chart` shows one patch per color, photographed in daylight next to white paper. With the ideal colors (pure blue, green, ...) skies turned green on the panel; with the measured ones they stay blue and more detail is kept. `palette_blend` mixes between both (0 = ideal, 1 = measured). The result is saved in `~/photos/dithered`.
4. The image is sent to the display (about 20 s), then the display goes into sleep mode.

**Minimum interval:** Waveshare recommends at least 180 s between two refreshes. A photo is always taken right away; the display shows it once the interval has passed. If several requests come in meanwhile, only the newest one is shown. The command line waits as well (or use `--force`). The time of the last refresh is kept in `~/photos/.last_refresh`, so this also works across reboots.

### Settings

All settings are in `~/zero-cam.conf` (template: [`zero-cam.conf.example`](zero-cam.conf.example)), e.g. camera and display rotation, image processing, triggers and web port. After changes: `sudo systemctl restart zero-cam`.

Logs: `journalctl -u zero-cam -f`

`--clear` sets the display to white without taking a photo. Use it before storing the camera for a longer time, so no image stays on the display.

Configuration in `camera_to_epaper.py`:
- `ROTATION = 90` – change to `-90` if the image is upside down
- Environment variable `EPD_LIB` – path to `.../python/lib` if the Waveshare library is located elsewhere

Testing camera and display separately:
```bash
rpicam-hello --list-cameras
rpicam-still -o test.jpg
python3 $(find ~/4inch_e-Paper_E -name epd_4in0e_test.py)
```

## Files

| File | Purpose |
|---|---|
| `install.sh` | Complete setup on a fresh Raspberry Pi OS |
| `zerocam.py` | Shared code: settings, photo storage, capture, image processing, display |
| `camera_to_epaper.py` | Command line: take a photo / show a saved one / clear the display |
| `zero_cam_server.py` | Web interface and photo triggers (systemd service `zero-cam`) |
| `zero-cam.conf.example` | Settings template |
| `switch_shutdown.py` | Shutdown via toggle switch (runs as a systemd service); starting is done by the firmware |
| `optimize_boot.sh` | Faster boot: turns off services the camera does not need, optional static IP |
| `switch_to_networkd.sh` | Faster boot: Wi-Fi via systemd-networkd instead of NetworkManager |

## Known pitfalls

- **DietPi does not work with the camera.** Sensor and kernel driver are detected, but `rpicam-apps` aborts with "only supports the Raspberry Pi platforms". The cause is most likely the stripped-down GPU firmware `start_cd` (a result of `gpu_mem=16`). Without the full firmware, ISP and VCHI are missing and `bcm2835-isp` does not show up. Solution: use Raspberry Pi OS.
- **The Waveshare library is not in the GitHub repo `waveshare/e-Paper`.** `epd4in0e.py` is missing there. It has to be downloaded as a separate ZIP from the Waveshare wiki. Write the `+` in the URL as `%2B` and put the URL in quotes.
- **The ZIP already contains a `4inch_e-Paper_E` folder.** Using `unzip -d` therefore creates a double nesting. The script finds the path automatically.
- **Display orientation:** The internal buffer is portrait (400×600), so the landscape image is rotated before output.
- **Pink/green horizontal bands in the photos (Pi Zero W):** they are not in the raw sensor data but come from the lens shading correction (`rpi.alsc`) of the camera software; the calibration tables themselves are smooth. `zerocam.py` therefore takes photos with a copy of the tuning file without `rpi.alsc` (in `~/.cache/zero-cam/`, rebuilt when the system file changes). The edges get slightly darker, which is hardly visible on the display. Switch back with `[camera] lens_shading = on`.
- **Dark photos in backlight, small field of view:** for a 1200×800 photo `rpicam-still` picks the 1536×864 sensor mode, which is a crop of the sensor center. With the sky in the picture, the auto exposure also keeps the sky and leaves the garden dark. The camera therefore uses the sensor HDR of the Camera Module 3 (`[camera] hdr = on`, full field of view at 2304×1296). Without HDR, `mode = 2304:1296` keeps the full field of view, and `ev` makes the photos brighter.
- **Waveshare's `getbuffer()` dithers again.** It quantizes to its own pure palette, which would destroy an image dithered with other colors. `zerocam.py` therefore builds the panel buffer itself.
- **Toggle switch:** The shutdown only triggers when the switch is flipped to "off". If the switch is already "off" at boot (e.g. after plugging in the power), flip it on and back off once.
- **Shutting down from the web interface:** while the toggle switch is "on", GPIO3 stays at GND and the Pi may start again right away. To keep it off, use the switch.
- **Residual current after shutdown:** Even when shut down, the Pi still draws some current. To cut power completely, also disconnect the 5 V supply, but only once the green LED is off.

## Boot time

On a fresh Raspberry Pi OS the Pi Zero W needs about 2:35 min until everything is started (`systemd-analyze`). The biggest parts are cloud-init (about 30 s on every boot, only needed for the first setup) and NetworkManager (about 70 s).

```bash
~/optimize_boot.sh                  # run without sudo, then: sudo reboot
~/optimize_boot.sh --no-initramfs   # additionally boot without initramfs (recommended, see below)
~/optimize_boot.sh --undo
```

Measured on the Pi Zero W (`systemd-analyze`, the firmware time before the kernel is not included):

| Step | Boot time | Wi-Fi up |
|---|---|---|
| Fresh Raspberry Pi OS | 2:35 min | ~2:15 min |
| cloud-init and unneeded services off | 2:14 min | ~2:15 min |
| `switch_to_networkd.sh` | 1:41 min | ~58 s |
| swap only in zram | 1:04 min | ~44 s |
| firmware/kernel settings, more services off | 42 s | ~38 s |
| `--no-initramfs` | 36 s | ~32 s |

`--no-initramfs` also shortens the time before the kernel starts, because the firmware no longer loads the 10 MB initramfs from the SD card. The script only allows it if the kernel can mount the root file system by itself (ext4 on the SD card, no modules needed). If the Pi does not start any more, put the SD card into a PC and remove the `# zero-cam boot` block at the end of `config.txt` on the boot partition.

`--no-kms` (no HDMI graphics driver) was tested as well: the camera still works, but the boot is not faster, and an HDMI screen no longer shows a console. Not recommended.

What remains: the SD card itself (about 14 s until the root partition is ready; a fast A1/A2 card can help) and the general slowness of the single-core CPU.

Optional: a fixed IP address for Wi-Fi instead of DHCP, so the Pi does not have to wait for a lease after connecting:

```bash
~/optimize_boot.sh --static-ip                    # keep the current address, gateway and DNS
~/optimize_boot.sh --static-ip 192.168.1.50/24 --gateway 192.168.1.1 --dns 192.168.1.1
```

Missing values are taken from the current connection; the values are checked before anything is changed, and the new address is active after the reboot. Pick an address outside the router's DHCP range (or reserve it in the router), otherwise it may be handed out twice. `--undo` switches back to DHCP. If the Pi is not reachable afterwards, the Wi-Fi settings are in `/etc/netplan/90-NM-*.yaml` on the SD card.

The script disables cloud-init, Bluetooth (service and drivers), udisks2, `NetworkManager-wait-online`, `e2scrub_reap`, `rpi-eeprom-update`, `keyboard-setup`, `console-setup`, `sshswitch`, `systemd-network-generator`, sound, and the apt and man-db timers. It turns off the rainbow splash, lets the CPU run at full clock for the first 60 s (`initial_turbo`, no overclocking), makes the kernel quiet and skips the file system check of the boot partition. Swap stays only in compressed RAM (zram): the default also keeps a swap file `/var/swap` on the SD card and recreates it on every boot, which takes about 20 s on the Pi Zero W. Wi-Fi and the user stay configured. Automatic package list updates are off afterwards: update with `sudo apt update && sudo apt full-upgrade`.

The `zero-cam` service does not wait for the network, so the button works before Wi-Fi is up.

### NetworkManager → systemd-networkd

Even after that, NetworkManager takes over a minute: on Raspberry Pi OS Trixie it runs `netplan generate` several times at startup, about 17 s each on the Pi Zero W (a known problem, see [this write-up](https://hallard.me/speed-up-boot-time-on-pi-zero-with-raspbian-trixie/) and [WLAN-Pi/pi-gen#111](https://github.com/WLAN-Pi/pi-gen/issues/111)). `switch_to_networkd.sh` replaces it with `systemd-networkd` + `wpa_supplicant`:

```bash
~/switch_to_networkd.sh --dry-run   # show the files it would write, change nothing
~/switch_to_networkd.sh             # switch, then: sudo reboot
~/switch_to_networkd.sh --undo      # back to NetworkManager, then: sudo reboot
```

Wi-Fi name, password (stored only as a hash), static IP or DHCP, gateway and DNS are taken from the current NetworkManager connection; its settings are kept for `--undo`. Only WPA/WPA2 with a password is supported. `/etc/resolv.conf` becomes a fixed file with the DNS server.

**Safety net:** on the first boot after switching, `zero-cam-net-check` waits up to 3 minutes for the network. If it does not come up, NetworkManager is restored and the Pi reboots once more, so it is reachable again after about 5 minutes. If the network works, the check removes itself. Still, have a way to reach the SD card in case something goes wrong.

## Open items / ideas

- [x] Confirm landscape rotation on real hardware
- [x] Photo trigger: button, interval, motion sensor
- [x] Ready LED
- [x] Image processing for the 6-color palette (contrast/saturation, dithering)
- [x] Respect a minimum interval between refreshes (180 s, Waveshare recommendation)
- [x] Optimize boot time (`optimize_boot.sh`)
- [ ] Boot time: test `switch_to_networkd.sh` on the real device and measure
- [x] Simple, lightweight web server (Python standard library, about 25 MB RAM):
  - browse the photos taken
  - web control (take a photo, clear the display)
  - send a saved photo to the e-Paper display

## License

[AGPL-3.0](LICENSE)
