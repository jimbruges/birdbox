# 🐦 BirdBox

<img src="docs/images/v3/v3-box-robin-out.jpg" alt="The printed BirdBox with its felt robin out of the hole" width="420">

A 3D-printed bird box for the **Arduino UNO Q** that names every bird it hears. It
listens through a microphone, identifies the species on-device with **BirdNET GLOBAL
6K V2.4** (6522 classes), and publishes every detection to **Arduino Cloud**. When it
hears a bird, a felt robin slides out of the hole on an **FS90R servo** rail, a
**Modulino Buzzer** plays an approximation of that species' song, and a **CSN-A2
thermal printer** in the base prints an encyclopaedia-style card for the bird.

No audio leaves the board. Inference runs on the UNO Q's Linux side in about 225 ms
per 3-second window, roughly 13× faster than real time.

**Build one:** the step-by-step guide, with photos of every step, is
[docs/project-hub.md](docs/project-hub.md) (also on Arduino Project Hub). This README
is the reference for the app: wiring, settings and how each part works.

## What's new in v3

- **A printed box made of flat panels** (base, front, two sides, back plate, roof,
  printer plate and cover) that screw together with M3 screws, in place of a wooden
  bird box. Everything is fitted and wired with the panels flat on the bench.
  See [`hardware/`](hardware/README.md).
- **The CSN-A2 thermal printer**, cheap and easy to buy, powered from the board.
- **A setup wizard** in the browser that tests every part as you go: it finds your
  buttons' pins, flips the servo if the bird goes the wrong way, finds your printer's
  image command, and tunes its feed, proportions and darkness.
- **Hear another garden.** A BirdBox can play, print and log the birds another
  BirdBox hears, through Arduino Cloud, with no microphone of its own. Or both: its
  own birds and another box's, kept apart, on four buttons.
- **A Wi-Fi hotspot** for setting up Wi-Fi from a phone when the box can't find a saved
  network, with a QR code on the back plate that joins it.

<img src="docs/images/v3/two-boxes-window.jpg" alt="Two bird boxes on a window ledge: the wooden one listens to the garden; the printed one has no microphone and plays its birds through Arduino Cloud" width="360">

```
mic ──► bricks/birdnet ──► Detection ──┬──► Arduino Cloud (results + settings) ──► another BirdBox (python/remote.py)
     48 kHz mono        BirdNET V2.4   ├──► SQLite log ──► receipts (card, scroll, register)
     3 s windows        on LiteRT      │                     │ + PhyloPic, Wikipedia, local LLM
                                       └──► Router Bridge ──► sketch ──┬──► FS90R servo on D9
                                                                       ├──► Modulino Buzzer (Qwiic)
                                                                       ├──► thermal printer (SCL/SDA UART)
                                                                       └──◄ buttons (D2, D3, + 2 optional)
```

| Piece | What it does |
|---|---|
| [`bricks/birdnet/`](bricks/birdnet/) | Custom Brick: microphone capture, 3 s windowing, BirdNET inference, range filter, mute during birdsong |
| [`python/main.py`](python/main.py) | Wires the Brick to Arduino Cloud, the servo, the buzzer, the printer, the buttons and the web pages |
| [`python/songs.py`](python/songs.py) | A simulated song for every species, as pitch sweeps the buzzer can play |
| [`python/receipts.py`](python/receipts.py), [`printer.py`](python/printer.py), [`birdinfo.py`](python/birdinfo.py), [`history.py`](python/history.py) | Receipt layouts, printer output, silhouettes and descriptions, and the detection log |
| [`python/remote.py`](python/remote.py), [`places.py`](python/places.py) | Following another BirdBox through the Arduino Cloud API, and its place name |
| [`python/setup_wizard.py`](python/setup_wizard.py), [`wifi.py`](python/wifi.py) | Back ends for the setup wizard's Cloud step and the Wi-Fi controls |
| [`sketch/sketch.ino`](sketch/sketch.ino) | MCU side: non-blocking servo moves, song playback, buttons and printer output, driven over the Router Bridge |
| [`assets/setup.html`](assets/setup.html), [`assets/index.html`](assets/index.html) | The setup wizard and the debug page, on port 7000 |
| [`hardware/`](hardware/) | The printed enclosure (STL, STEP and its FreeCAD script), drawings, and the outdoor mic holder |
| [`tools/`](tools/) | Arduino Cloud API scripts for the Thing variables and dashboards, and the Wi-Fi helper |
| [`docs/project-hub.md`](docs/project-hub.md) | The build guide |
| [`docs/assembly/`](docs/assembly/) | CAD assembly sheets, one per step, and a PDF of all of them |
| [`docs/arduino-cloud.md`](docs/arduino-cloud.md) | Arduino Cloud Thing and dashboard setup by hand |
| [`docs/plan-v3.md`](docs/plan-v3.md), [`plan-v2-printer.md`](docs/plan-v2-printer.md) | How v3 and the printer stage were designed and tested |

## What you need

| Part | Notes |
|---|---|
| Arduino UNO Q | 2 GB or 4 GB, set up in Arduino App Lab and on Wi-Fi |
| [Arduino Modulino Buzzer](https://www.amazon.co.uk/Arduino-Modulino-ABX00108-Interface-Programmable/dp/B0F8X44555) (ABX00108) + Qwiic cable | Optional. Without it everything works and birdsong is silent. |
| [FS90R continuous-rotation micro servo](https://www.amazon.co.uk/DIYmalls-Feetech-Continuous-Rotation-Microbit/dp/B092VN3MTX) | SG90-size, so it fits the printed rail. Driven straight from a pin. |
| [CSN-A2 thermal printer](https://thepihut.com/products/mini-thermal-receipt-printer) (The Pi Hut) or the cheaper [embedded 58 mm printer](https://www.amazon.co.uk/SHUAIGUO-1-Embedded-Printing-Apparatus-Self-Service/dp/B0DSJ79384/) | Optional. 58 mm paper, TTL serial, on the MCU's serial pins. Plus a roll of 58 mm thermal paper. |
| 2–4 [16 mm panel-mount momentary push buttons](https://thepihut.com/products/16mm-panel-mount-momentary-pushbutton-black) | Optional. Normally open; each goes from a pin to GND. |
| [Anker 332 USB-C hub](https://www.amazon.co.uk/Anker-Display-MacBook-Thinkpad-Laptops/dp/B0BQLLB61B/) | Powers the UNO Q through its PD-in port and the mic through its data port. The [Arduino USB-C Hub](https://store.arduino.cc/products/usb-c-hub-8-in-1) (TPX00241) works too. |
| [USB-C to USB-C cable](https://www.amazon.co.uk/Anker-Charging-MacBook-Galaxy-Charger-Black/dp/B088NRLMPV/) and a USB-C charger of at least 15 W | The printer runs from the board's 5V, so a 5 W charger isn't enough. |
| [Dupont jumper wires](https://www.amazon.co.uk/Yakomon-240pcs-Multicolored-Dupont-Breadboard-MF-MM-FF/dp/B09KR7Z4PF/) (M-F, M-M, F-F) | All the wiring. One is soldered to each button tab. |
| A small bird | A [felt clip-on robin](https://www.amazon.co.uk/Christmas-Robins-Clip-On-decorations/dp/B00KX0LKTM) is ideal. |
| [Mini USB microphone](https://www.amazon.co.uk/Microphone-RILL-Cancelling-Omnidirectional-Recording/dp/B0HN2GWC96/), a USB-C to USB-A adapter and a [USB-C extension cable](https://www.amazon.co.uk/AXFEE-Extension-Extender-Transfer-MacBook/dp/B0DDY62YDM/) | Optional: not needed for a box that plays another BirdBox's birds. The mic goes outside; the extension runs it to the hub's USB-C data port. See [Microphones](#microphones). |
| 3D-printed enclosure | Eight parts, PLA or PETG: see [`hardware/README.md`](hardware/README.md#printed-enclosure). |
| M3 self-tapping screws | 10 × M3 × 10 and 8 × M3 × 12 countersunk, 8 × M3 × 8 and 4 × M3 × 10 pan head. 3 mm wood screws also work. |
| Arduino Cloud account | Free plan for the five-variable dashboard; Maker plan for all 42 variables and for sending birds to another BirdBox. See [Arduino Cloud setup](#arduino-cloud-setup). |

The build guide's [Components and supplies](docs/project-hub.md#components-and-supplies)
has prices and the full screw list.

## Wiring

![BirdBox v3 wiring on the UNO Q header: servo on D9, 3V3 and GND; buttons on D2–D5 with a shared GND; printer RX on SCL, TX on SDA, power on 5V; Modulino Buzzer on Qwiic](docs/images/v3/wiring-v3.png)

| From | To |
|---|---|
| FS90R orange (signal) | **D9** |
| FS90R red (V+) | **3V3** (the printer has 5V) |
| FS90R brown (GND) | **GND** |
| Button 1 (prints the bird card by default) | **D2** |
| Button 2 (prints the daily summary by default) | **D3** |
| Buttons 3 and 4, optional (another BirdBox's card and summary) | Any free pin, e.g. **D4** and **D5**. Set them in the wizard. |
| The buttons' other tabs, joined together | **GND** |
| CSN-A2 RX (data in) | **SCL** (D21, MCU TX) |
| CSN-A2 TX (data out), optional | **SDA** (D20, MCU RX), for status replies |
| CSN-A2 GND | **GND** |
| CSN-A2 power (VH) and its GND | **5V** and **GND** |
| Modulino Buzzer | **Qwiic** connector |
| USB-C hub | Hub's cable → UNO Q's USB-C port; charger → hub's **PD-in** port |
| Microphone | Mic → USB-C adapter → USB-C extension → hub's USB-C **data** port |

- **Pins are settings.** The servo can use D2, D3 or D5–D13; buttons any free digital
  (D2–D13) or analog (A0–A5) pin; the printer SCL/SDA or D0/D1. The wizard finds a
  button's pin when you press it, refuses a pin that's already in use, and draws the
  wiring diagram from your settings.
- **The printer on 5V** was tested in the printed enclosure. Printing draws a lot of
  current, so use a charger of at least 15 W. If prints fade or the board restarts
  while printing, give the printer its own 5–9 V, 2 A supply, with its GND still joined
  to the board's, and the servo's red wire can go back to 5V. The base has cable-tie
  slots for a USB power breakout for that supply.
- **The UNO Q's pins are 3.3 V.** The CSN-A2's TTL serial connects directly. An RS-232
  printer needs a MAX3232 module.
- **The board's TX goes to the printer's RX.** Go by the labels on the printer's cable.

> **Why the hub?** The UNO Q's USB-C port only *takes* power: it never supplies
> 5 V to what's plugged into it, even when the board runs from VIN. A USB mic
> plugged straight into the board, or through a plain adapter, gets no power and
> never shows up. A USB-C hub with power passthrough fixes that and powers the board
> at the same time, so nothing needs to go on VIN.

### Microphones

The mic has to be outside to hear birds well; the box can stay indoors. Any USB mic
works. An analog mic also works on the 3.5 mm **TRRS** jack of the UNO Media Carrier
(ASX00083), but it must be a 4-pole headset plug (CTIA); a plain TS/TRS lavalier plug
only records noise.

[`hardware/birdbox-mic-holder.stl`](hardware/) is a small outdoor housing for the
[Pi Hut Mini USB Microphone](https://thepihut.com/products/mini-usb-microphone) and its
USB-C to USB-A adapter. Plug the mic into the adapter and the adapter into the
extension cable, fit them in the holder with the cable out of the back, and fill the
holder with silicone sealant or hot glue to waterproof it. **Keep the microphone's
sound port clear**: cover it with tape while you fill, and remove it afterwards. Use
the debug page's **Recorded sample** to check the mic still hears clearly.

## Building the box

The full build, with a photo of every step, is in the
[build guide](docs/project-hub.md#step-1-print-the-parts). In short:

1. **Print** the eight parts in [`hardware/`](hardware/README.md#printed-enclosure).
   Only the front needs supports, under the rack.
2. **Fit the parts to their panels** while they lie flat: buttons and the printer (in
   its plate, turned so its solid block is at the front) in the base, the servo and
   bird on the front, the Modulino on the right side, the UNO Q on the back plate.
3. **Wire everything** to the UNO Q with the panels still flat.
4. **Close up:** base onto the back plate, front on the base, the hub in the top, the
   right side, the left side, then the roof and the back plate's top screws.
5. **Fit the cover**, with the paper through its slot, and hang the box on a wall screw
   through the keyhole.

[`docs/assembly/`](docs/assembly/) has a CAD sheet for each part of the assembly, and
`hardware/drawings/` shows where every part and cable goes, with the clearances.
The servo rail is based on
[Linear servo using SG90 9g servo](https://www.printables.com/model/1566678-linear-servo-using-sg90-9g-servo)
by **lingeswaran** (CC BY), built into the front panel. On its own, the original
assembly (`hardware/birdbox-servo-assembly-print-in-place.stl`, mounting face on the
plate, organic supports) and `servo-gear.stl` fit inside any box.

## Install

On the board (App Lab terminal, SSH or `adb shell`):

```bash
cd ~/ArduinoApps
git clone https://github.com/jimbruges/birdbox.git birdbox
```

The app then shows up under **My Apps** in Arduino App Lab. Start it from App Lab, or:

```bash
arduino-app-cli app start ~/ArduinoApps/birdbox
arduino-app-cli app logs ~/ArduinoApps/birdbox --follow
```

The first start downloads ~40 MB into `models/birdnet/` (the FP16 model, the label
set and the range-filter model) and installs `ai-edge-litert`, so give it a few
minutes and an internet connection. Later starts use the cache. You should see:

```
BirdNET:  Microphone connected: ...
BirdNET:  Listening at 48000 Hz, 3s windows, hop 3.00s, threshold 0.50
BirdBox:  Sketch connected, rail in
BirdBox:  Modulino Buzzer found
```

On every boot the sketch drives the rail inwards once, so it always starts at the
inner stop. The app starts without a microphone and checks for one every 10 s, so
you can plug one in or swap it while it runs.

Then open the [setup wizard](#setup-wizard).

## Wi-Fi and the setup hotspot

Install the Wi-Fi helper once, on the board:

```bash
cd ~/ArduinoApps/birdbox && sudo sh tools/wifi/install.sh
```

It runs an open hotspot called **BirdBox-Setup**, the same name on every box, so one "join Wi-Fi" QR code
(`WIFI:T:nopass;S:BirdBox-Setup;;`) works for all of them. The back plate has that
code printed into it ([how to colour it](hardware/README.md#back-plate-qr-code)).

- **Dual mode** (the UNO Q's WCN3990 chip): the hotspot stays up **all the time**, on
  2.4 GHz channel 6 on a second Wi-Fi interface, `ap0`, beside the box's own Wi-Fi,
  so the QR code always works. The box's Wi-Fi can be on 2.4 or 5 GHz: the radio
  takes turns between the two channels. Joining a network keeps the hotspot up (a
  phone on it keeps the page); if that fails for a reason other than the password,
  the box tries once more with the hotspot down, so a 2.4 GHz network on another
  channel can always be joined. `ap0` is made at every boot by `birdbox-ap0.service`
  ([`tools/wifi/wifi_iface.py`](tools/wifi/wifi_iface.py), from the
  [INTERCOM](https://github.com/jimbruges/intercom) project; nothing to install).
- **Single mode** (a chip that can't run both): the hotspot starts whenever the box
  can't find a saved Wi-Fi network for a couple of minutes (a new house, a changed
  password), and takes the box off Wi-Fi while it's up.

The installer says which mode the board is in. Join the hotspot from a phone: a sign-in page opens on the BirdBox debug page, where the
**Wi-Fi** card lists the networks around and joins one with its password. With a
printer, the box also prints a slip saying what to join. In single mode, when the
hotspot isn't used for 5 minutes, the box tries its saved networks again, so a router that was off comes
back by itself.

The debug page's Wi-Fi card (and the wizard's Wi-Fi step) also work on your normal
network: see the signal, join another network, save one that's out of range for
later, forget one, or start the hotspot by hand. After joining, the box is at
`http://<hostname>.local:7000`. `sudo sh tools/wifi/install.sh --uninstall` removes it
all. Details in [docs/plan-v3.md](docs/plan-v3.md#wi-fi-hotspot-and-captive-portal).

## Automatic updates

Install the updater once, on the board:

```bash
cd ~/ArduinoApps/birdbox && sudo sh tools/update/install.sh
```

Every hour (and 5 minutes after boot) it fetches `main` from GitHub. When there are
new commits it fast-forwards the checkout, re-runs any setup script whose files
changed (`tools/wifi/install.sh` if the Wi-Fi helper is installed, and its own
installer), clears the sketch build cache if the sketch changed, and restarts the app
with `arduino-app-cli` if it was running.

It never overwrites your work: if the board has local commits, is on another branch,
or has local edits to a file the update changes, it stops and the debug page's
**Updates** card says why. Switch it off with **Update automatically** (Settings →
Updates on the debug page, or the BirdBox Pro dashboard); **Check now** on the card runs a check straight away.
It runs as root from systemd (`birdbox-update.timer`, `birdbox-update.path`), because
the app's container can't restart the app; git and `arduino-app-cli` run as the app
folder's owner. Logs: `journalctl -u birdbox-update -e`. `sudo sh tools/update/install.sh
--uninstall` removes it.

## Setup wizard

<img src="docs/images/v3/wizard/welcome.png" alt="The setup wizard's welcome page, with the steps listed on the left" width="560">

Open `http://<board-ip>:7000/setup.html`, or **Open the setup wizard** at the top of the
debug page. It runs on the debug UI, which is on by default. Each step tests the real
hardware and saves as you go; `setup.html#printer` (or any step's id) opens a step
directly. It works on a phone.

| Step | What it checks or sets |
|---|---|
| Welcome | What you'll need |
| Wi-Fi | The connection and signal; join, save or forget a network (needs the [Wi-Fi helper](#wi-fi-and-the-setup-hotspot)) |
| Arduino Cloud | The board's connection and Thing; saves an API key; creates the Thing's variables and the Free, or Free and Pro, dashboards |
| Board and power | The sketch is answering; the wiring diagram for your settings |
| Listening | Microphone (live level meter), another BirdBox, or both; picks the other unit from your Things |
| Buzzer | Modulino found; plays a test song |
| Servo and bird | Signal pin; direction ("did the bird come out?", reversed if not); speed, travel, overrun and hold |
| Buttons | Press and hold a button and the wizard finds its pin; what each of the four does |
| Printer | Preset (CSN-A2, RS PRO, USB or none); wiring and baud; text test; image command; feed; proportions from a 30 mm square; darkness; which way up; a real card |
| Location | Latitude, longitude, range filter |
| Finished | The whole setup, the wiring, and anything that doesn't fit together |

While the wizard looks for a button's pin, every button's action is paused, so pressing
one doesn't print. Settings that are valid alone but don't work together (a button
that prints with printing off, a pin used twice, following another BirdBox with none
chosen, the range filter with no location) are listed on the Finished step and the
debug page, each linked to the step that fixes it.

## Arduino Cloud setup

| BirdBox Pro | BirdBox Free |
|---|---|
| ![BirdBox Pro dashboard: listening status, last bird, confidence gauge, detection log, charts, switches and calibration sliders](docs/images/dashboard-pro-desktop.png) | ![BirdBox Free dashboard: last bird, detections today, three switches, a list of birds heard and a detections chart](docs/images/dashboard-free-desktop.png) |

1. **Connect the board:** App Lab → **Settings → Arduino Cloud → Connect device**.
   Wait for **Connected**. The board is now the Associated Device of a Thing at
   [app.arduino.cc/things](https://app.arduino.cc/things).
2. **Add the variables.** The easy way: create an API key at
   [app.arduino.cc/api-keys](https://app.arduino.cc/api-keys), paste it into the
   wizard's **Arduino Cloud** step, and press **Create them**. It adds the variables
   and the dashboards, named after the Thing ("BirdBox Pro - Birdbox 2"), and never
   changes a dashboard that shows another Thing's variables. Or use
   `tools/setup_cloud.py` ([quick setup](docs/arduino-cloud.md#quick-setup-with-the-api)),
   or add them by hand from [docs/arduino-cloud.md](docs/arduino-cloud.md). Names must
   match exactly.
3. **Start the app.** Any variable with no Cloud value yet is seeded from the board's
   current value on first connect.

There are 42 variables (34 without the printer). **On the Free plan (5 variables per
Thing)**, create only `last_species`, `detections_today`, `servo_enabled`,
`birdsong_enabled` and `debug_ui` (the **BirdBox Free** dashboard uses exactly these),
then set everything else in the wizard or the debug page. Settings are saved on the
board (`data/settings.json`) and survive restarts. Every variable is optional.

The API key is saved on the board in `data/cloud-credentials.json` (mode 600,
gitignored), after the wizard checks it with Arduino Cloud. It's sent from the browser
to the board over plain HTTP, so enter it on your own network.

### Settings — permission _Read & Write_ (Cloud → board)

| Variable | Cloud type | Range | Default | What it does |
|---|---|---|---|---|
| `min_confidence` | Floating Point Number | `0.01`–`0.99` | `0.5` | Score a species must reach to count as detected. Clamped. |
| `sensitivity` | Floating Point Number | `0.5`–`1.5` | `1.0` | Steepness of BirdNET's score curve. See [Tuning detection](#tuning-detection). Clamped. |
| `cooldown_seconds` | Integer Number | `0`+ | `30` | Quiet period **per species**. `0` reports every window; `300` gives at most one blackbird every 5 min. |
| `range_filter` | Boolean | | `false` | Restricts BirdNET to species plausible at `latitude`/`longitude` and the time of year. |
| `latitude` | Floating Point Number | `-90`–`90` | `0.0` | Decimal degrees, **north** positive. Cambridge UK is `52.2053`. |
| `longitude` | Floating Point Number | `-180`–`180` | `0.0` | Decimal degrees, **east** positive. Cambridge UK is `0.1218`, New York `-74.0060`. |
| `servo_enabled` | Boolean | | `true` | Master switch for the servo. Detections still reach the Cloud when off. |
| `birdsong_enabled` | Boolean | | `true` | Plays a simulated song for each detected species on the Modulino Buzzer. |
| `hold_for_song` | Boolean | | `true` | Keeps the bird out until its song has finished, plus 0.3 s. |
| `travel_ms` | Integer Number | `50`–`3000` | `320` | Stop-to-stop travel time, expressed at 100% speed. The main calibration value. |
| `travel_in_ms` | Integer Number | `0`, `50`–`3000` | `0` | Travel time for the move *in*, at 100% speed. `0` means the same as `travel_ms`. Set it if the servo runs faster one way and grinds on the stop. Not a Cloud variable: set it from the debug page. |
| `servo_speed` | Integer Number | `10`–`100` | `40` | Percent of full speed. A move takes `travel_ms × 100 / servo_speed + home_overrun` (`travel_in_ms` for the move in, when set). |
| `home_overrun` | Integer Number | `0`–`1000` | `30` | Extra drive time into each stop, so the rail always seats. |
| `hold_ms` | Integer Number | `0`–`30000` | `500` | How long the bird stays out. With `hold_for_song` on, this is the minimum. |
| `servo_command` | Character String | `in` `out` `test` `stop` `song` `card` `summary` `line` `card_cloud` `summary_cloud` `line_cloud` | `""` | Test and print commands from a **Messenger** widget. Cleared by the app after each command. |
| `debug_ui` | Boolean | | `true` | Switches the [setup wizard and debug page](#debug-web-ui) on port 7000 on and off. |
| `printer_enabled` | Boolean | | `true` | Master switch for the [printer](#thermal-printer-and-buttons). With no printer attached, prints are skipped. |
| `print_each_detection` | Boolean | | `false` | Prints one compact line per detection, building a scroll. |
| `card_picture` | Boolean | | `true` | PhyloPic silhouette on the bird card. |
| `card_song` | Boolean | | `true` | Vocalisation Chart on the bird card. |
| `card_description` | Boolean | | `true` | Short encyclopaedia entry on the bird card. |
| `card_llm` | Boolean | | `true` | Write that entry with the local LLM (otherwise the first sentence of Wikipedia). |
| `card_credits` | Boolean | | `true` | Print the small picture and text credits on the card. |
| `summary_hour` | Integer Number | `-1`–`23` | `-1` | Prints the daily summary at this hour. `-1` is off. |

`latitude` and `longitude` of exactly `0.0, 0.0` mean "not set", so the range filter
stays off until you enter real coordinates.

### Results — permission _Read Only_ (board → Cloud)

| Variable | Cloud type | Example | Notes |
|---|---|---|---|
| `last_species` | Character String | `Eurasian Blackbird` | Common name, in the `BIRDNET_LOCALE` language. |
| `last_scientific_name` | Character String | `Turdus merula` | Stable across locales. |
| `last_confidence` | Floating Point Number | `0.743` | `0`–`1`, 3 decimals. |
| `last_detection_at` | Character String | `2026-11-05T07:14:22` | ISO 8601, board time (UTC unless you changed the board's timezone). A new value is a new bird for a BirdBox following this one. |
| `detections_today` | Integer Number | `47` | Resets at midnight, board time. |
| `species_today` | Integer Number | `9` | Distinct species today. Resets at midnight. |
| `listening` | Boolean | `true` | `true` only while a microphone is open. Your "is it alive" light. |
| `servo_state` | Character String | `in` | `in`, `out`, `moving`, or `unknown` (after a `stop` mid-travel). |
| `detection_log` | Character String | `07:14 European Robin 92%` | One line per detection, for a Messenger widget to show as a running log. |

## Another BirdBox's birds, through Arduino Cloud

<img src="docs/images/v3/wizard/listen.png" alt="The wizard's Listening step, set to follow another BirdBox called Jims Garden" width="560">

**Listening** (`listen_mode`) can be this unit's microphone, another BirdBox, or both:

| Mode | Microphone | Another BirdBox's birds |
|---|---|---|
| This unit's microphone (default) | Yes | – |
| Another BirdBox | Not needed | Played, printed and logged as this unit's own |
| Both | Yes | Logged separately, with their own cards and summary |

- **Another BirdBox:** this unit plays the song, pushes the bird out, logs it and
  prints the card for each bird the other unit hears. Put it anywhere with Wi-Fi.
- **Both:** the microphone for this unit's own birds, and the other unit's birds
  logged separately, with their own cards and daily summary on the optional buttons
  3 and 4. They sing with `cloud_birdsong_enabled` and move the bird with
  `cloud_servo_enabled` (by default, hold button 3 or 4 to switch them). They aren't
  counted in this unit's Cloud variables, and the daily summary prints this unit's
  register and then the other's.

Choose the other unit in the wizard's **Listening** step, from the Things in your
Cloud space, or paste its Thing ID. `python/remote.py` reads its `last_species`,
`last_scientific_name`, `last_confidence`, `last_detection_at` and location from the
Arduino Cloud API every 5 seconds, so this unit needs an API key, and the other unit
needs the full variable set (Maker plan). A Thing can't read another Thing's variables
on the device, hence the API. On start-up the other unit's last bird is the baseline,
so a restart doesn't replay it. Two birds within one poll arrive as one (the last).

<img src="docs/images/v3/receipt-from-another-birdbox.png" alt="A bird card from another BirdBox: a black band says FROM JIMS GARDEN, nearby, near York, above the Redwing card" width="300">

**Receipts from another BirdBox** start with a black band: **FROM** its Thing name, its
distance and direction from this box ("206 km S", or "nearby"), and where it is ("near
York"). The place name is looked up once from OpenStreetMap's Nominatim, at village
level, and cached in `data/places.json`; until then, or offline, the band shows the
coordinates. Scroll lines get a small name tag. The band costs about 7 mm of paper.

The debug page shows a card for the box being followed: whether it's being read (or
the error), its last bird, today's count, its recent birds, and a preview and **Print
this** for each of its receipts. The new `servo_command` words and button actions
`card_cloud`, `summary_cloud` and `line_cloud` print its receipts.

## Calibrating the rail

An FS90R is a **continuous-rotation** servo: the pulse width sets speed and
direction, not an angle, and there is no position feedback. The rail's two hard
stops do the positioning. Every move drives towards one stop for
`travel_ms × 100 / servo_speed + home_overrun` milliseconds, then the servo is
detached so it stops pushing.

The wizard's **Servo and bird** step walks through this. The defaults (`travel_ms`
320, `servo_speed` 40, `home_overrun` 30, `hold_ms` 500) were tuned on the first
wooden box's rail with the servo on 5V. On the printed front panel with the servo on
3V3, mine runs at 85 % speed and 690 ms travel. To tune by hand, use the debug page's
Servo card or the dashboard's Messenger widget (`servo_command`):

| Command | What it does |
|---|---|
| `out` | Drive to the outer stop. |
| `in` | Drive to the inner stop (`home` works too). |
| `test` | The full detection action: out, sing the European Robin (if `birdsong_enabled`), hold, in. |
| `stop` | Stop immediately. |
| `song` | Play the song only, for the last detected species (the European Robin if nothing has been heard yet). |
| `card` | Print the bird card for the last species heard (with a printer attached). |
| `summary` | Print the daily summary. |
| `line` | Print a scroll line for the last detection. |
| `card_cloud`, `summary_cloud`, `line_cloud` | The same receipts for the BirdBox this one follows. |

1. Set `servo_speed` to how fast you want the bird to move.
2. Send `out`, then `in`. If the bird stops short of a stop, raise `travel_ms` (out) or
   `travel_in_ms` (in). If the servo keeps grinding against the stop, lower that
   direction's travel or `home_overrun`. A servo often runs faster one way, so the two
   directions may need different times.
3. Send `test` and adjust `hold_ms` for how long the bird stays visible.

An FS90R is not linear in speed, so recheck after changing `servo_speed`.

**Rail goes the wrong way?** Turn on *Reverse direction* (`servo_reverse`) in the
wizard or the debug page. **Servo creeps when idle?** It shouldn't, since the sketch
detaches it, but you can trim `NEUTRAL_US` (default `1500`) a few µs either way at the
top of `sketch/sketch.ino`.

**Board resets when the servo moves?** That's the servo's stall current. Try a
stronger charger for the hub, or add a bulk capacitor (e.g. 470 µF) across the servo's
power and GND.

The built-in LED lights while the bird is moving or out, so you can test the whole chain
— mic → BirdNET → Bridge → MCU — with nothing attached. The sketch logs `Buzzer
found` and `BirdBox servo ready, retracting` to the serial monitor
(`arduino-app-cli monitor`).

## Silent hours

By default the bird stays in and the buzzer stays quiet from 21:00 to 07:00. Birds
heard then are still identified, logged, sent to Arduino Cloud and printed; only the
movement and song are skipped, so nobody is woken by a tawny owl. The test buttons on
the debug page and in the wizard still work. Set the hours, or switch them off, in the
wizard's **Silent hours** step or under Settings → **Silent hours** on the debug page
(the Servo card shows when they're active), or on the BirdBox Pro dashboard. The window can cross midnight; the times
follow the **Time zone** setting (the wizard's Silent hours step, which offers your
phone's time zone, Settings → Location, or the dashboard), because the app's container runs on UTC.

## Birdsong

A piezo plays one pitch at a time, so each song is a list of pitch sweeps in
`python/songs.py`. The songs are approximations, not recordings:

1. **70 UK species** have a predefined song: a generated sequence of sweeps, notes
   and trills set to roughly match the species' pitch range and rhythm. They cover
   garden birds (blackbird, great tit, chaffinch, wren…), woodland and farmland
   (woodpeckers, yellowhammer, skylark…), summer visitors (swallow, swift,
   nightingale…), water and coast (mallard, curlew, herring gull…), and raptors and
   owls (red kite, buzzard, tawny owl…).
2. A species **in the same genus** as one of those borrows its song, re-pitched and
   re-timed, so it sounds similar but not identical.
3. **Anything else** gets a song generated from its scientific name — a trill,
   whistle, chirps, warble or sweeps. The same species always sounds the same.

The log says which: `Playing birdsong for Turdus merula once the bird is out
(curated, 2.4 s)`. Add or change a song in the `CURATED` table; the helpers `note`,
`sweep`, `rest`, `trill`, `run`, `drum`, `warble` and `harsh` keep each one short.

With the servo on, the song starts once the bird reaches the outer stop, and (with
`hold_for_song`) the bird retracts only after the song ends.

**The box doesn't answer itself.** BirdNET keeps analysing during a song, but any
3-second window that overlaps the song is not reported. The quiet period runs from
when the song is sent, through the bird's out move, to the end of the song plus
0.5 s (`BIRDSONG_MUTE_TAIL_S` in `python/main.py`).

## Thermal printer and buttons

BirdBox prints onto 58 mm thermal paper, styled like an entry in an old
encyclopaedia. Everything here is optional: with no printer or buttons connected the
box works as before, and every receipt can still be previewed on the
[debug page](#debug-web-ui), at exactly the size it would print.

| Bird card (button 1) | Minimal card | Scroll | Daily summary (button 2) |
|---|---|---|---|
| <img src="docs/images/receipts/bird-card.png" width="230" alt="Bird card: headword, scientific name, time, counts, silhouette, encyclopaedia entry and Vocalisation Chart"> | <img src="docs/images/receipts/bird-card-minimal.png" width="230" alt="Minimal bird card with name, time and counts"> | <img src="docs/images/receipts/scroll.png" width="230" alt="Five scroll lines, one per detection"> | <img src="docs/images/receipts/daily-summary-example.png" width="230" alt="Daily register with top species bars and a 24-hour activity chart"> |
| 38 mm | 15 mm | 1.6 mm a line | 36 mm (example data) |

### What it prints

- **Bird card** (button 1, or `card`). For the last species heard: the name, the
  scientific name, when it was heard, how sure BirdNET was, and how many times it's
  been heard today and in total. Optionally, each switchable from the dashboard:
  - a silhouette from [PhyloPic](https://www.phylopic.org/), beside the text so it
    costs no extra paper, with the artist and licence credited
  - a short encyclopaedia entry (see below), credited to Wikipedia. It's fitted to at
    most five lines and always ends on a complete sentence.
  - a **Vocalisation Chart**: the buzzer song for the species as pitch (1–8 kHz, log
    scale) against time
  - a one-line credit for the picture and text, in small type (`card_credits`).
    Many PhyloPic images are CC BY, which requires credit, so leave it on if you
    share prints.
- **Scroll** (`print_each_detection`). One line per detection, with the date, time,
  species and confidence in 10 px bold (about 1.6 mm a line), and no gap between
  lines, so the paper builds into a list of the day's birds. **Scroll line text size**
  on the debug page goes down to 9 px.
- **Daily summary** (button 2, `summary`, or automatically at `summary_hour`). The
  day's detections and species, the top five species, and activity over the last 24
  hours.
- **Another BirdBox's receipts** (`card_cloud`, `summary_cloud`, `line_cloud`), with
  the [FROM band](#another-birdboxs-birds-through-arduino-cloud).

Every detection is logged to SQLite (`data/birdbox.db`) for the counts and the
summary. Silhouettes and descriptions are fetched in the background the first time a
species is heard, and cached in `data/birdinfo/`, so a button press prints straight
away.

### Encyclopaedia entries from the local LLM

The bird card's entry is written on the board by the `arduino:llm` brick (Qwen 3.5
0.8B on a UNO Q):

- The model is given the introduction of the species' Wikipedia article and asked to
  condense it into two sentences, adding nothing.
- Each reply is checked against that text. If it uses words the source doesn't
  contain, it's rejected and the card falls back to the article's first sentence.
- An entry takes 30–100 s, so each species keeps one cached entry. A print uses it
  straight away and a new one is written for next time, focusing on something else
  (plumage, range, food or behaviour), so cards don't repeat word for word.
- The debug page's Printer card shows the last prompt, reply and grounding score.

The model needs about 480 MB of RAM, which fits alongside BirdNET on a 2 GB UNO Q.
To run without it, remove `arduino:llm` from `app.yaml` or switch off `card_llm`;
cards then use the first sentence of Wikipedia.

### The CSN-A2 printer

The printed enclosure is built around the CSN-A2, a common 58 mm panel printer. It's on
the MCU's serial pins: the sketch streams each receipt out of `Serial3`, a hardware
UART on the **SCL/SDA** header pins. (D0/D1, `Serial1`, also works, but it's the
MCU's Zephyr console, so a line of boot text prints every time the MCU resets. Pick it
with **Printer UART** if you need to.)

The app's defaults are for the RS PRO printer, so choose the **CSN-A2** preset in the
wizard's Printer step. It sets:

| Setting | CSN-A2 | RS PRO 178-5731 |
|---|---|---|
| Image command | **GS v 0** | ESC K |
| Serial speed | 9600 (check its self-test page: hold FEED while powering on) | 9600 |
| Feed after card and summary | **51 mm** in the printed base | 22 mm |
| Print darkness | **heat time**, chosen from a test strip | not supported |

Then tune the **vertical scale** (`printer_stretch`): the CSN-A2 prints pictures
slightly squashed top to bottom. The wizard prints a 30 mm square; enter its measured
width and height and it sets the scale to width ÷ height (136 % on mine). It repeats
whole dot rows, so the print stays crisp. **Print darkness** (`printer_heat`) sends
`ESC 7` before every job; the wizard's darkness strip prints black, grey and fine
lines at heat times 60–220 to pick from, and 0 leaves the printer's own setting.

In the printed base the printer lies face down with its paper slot to the front,
clamped into its plate, and the plate is fitted turned round so the CSN-A2's paper
door can open. The paper comes out through a serrated slot in the cover, so receipts
tear cleanly either way. If they come out upside down, **Flip the whole receipt**
turns them round.

The CSN-A2's mini USB port is a USB printer-class device, but the UNO Q's kernel has no
`usblp` driver, so it doesn't appear: use the serial pins.

### Other printers

**RS PRO 178-5731** (an SPRT SP-RMD9, the printer in the wooden box): 58 mm paper, 384
dots per line, a 3 KB buffer, and a 103 × 57 mm panel cutout with 55 mm of depth. It
needs **its own 5–8.5 V, 3 A supply**, never the board's 5V pin, and its serial port is
RS-232 or TTL depending on the model: an RS-232 one needs a MAX3232 module (the
self-test page says which).

| SP-RMD9 serial pin (5-pin / 10-pin socket) | UNO Q |
|---|---|
| RXD, data in (3 / 3) | **SCL** (D21, TX) |
| TXD, data out (2 / 2), optional | **SDA** (D20, RX). Lets the app check the printer is there. |
| CTS, busy (4 / 8), optional | A free pin such as **D4**, set as *Busy (CTS) pin* |
| GND (5 / 5) | **GND** |

- **Image command:** the SP-RMD9 prints images with `ESC K` (8-dot-tall bit-image
  lines) and doesn't understand ESC/POS `GS v 0`. For other printers, try the image
  tests in the wizard or on the debug page.
- **Speed:** it ships at 9600 baud, 8N1. To change it, hold **LF** while powering on,
  release after three flashes, step through the settings with **SEL**, change values
  with **LF**, and save with **LF** then **SEL**. At 9600 a 37 mm card takes about
  15 s to send; at 115200 about a second.
- **Busy line and pacing:** the printer prints at up to 30 mm/s. If data arrives faster
  than it prints, the buffer overflows and the rest of the receipt prints as garbage.
  Wire its CTS to a free pin and set **Busy (CTS) pin**, so the sketch pauses while it's
  busy; and **Print speed** (default 10 mm/s) limits how fast image data is sent.
- **Print direction:** its factory setting is *Reverse*, which turns each printed line
  180°; the app pre-rotates image lines to match (**Printer set to Reverse
  direction**).

**USB printers:** set **Connected to** to *USB*. The app uses `/dev/ttyACM*` or
`/dev/ttyUSB*` (at the **Serial speed**) or `/dev/usb/lp*`.

**Print quality** on any thermal printer: a head can only heat so many dots in one row,
so the receipts avoid long solid runs: rules are 2-dot dashes, and bars and the
Vocalisation Chart are drawn in a 2×2-block grey. If prints are faint or patchy, slow
**Print speed**, raise the darkness, or give the printer more current.

**Nothing at power-up:** the SCL/SDA UART stays silent until the app starts it, so the
printer prints nothing when the board boots or the app restarts. The sketch buffers
4 KB and feeds the UART from `loop()`, so printing never stalls the servo or the
buzzer. With no printer attached, every print is skipped with a log line, and the
printer isn't polled.

**Printer settings** (in the wizard and the debug page, saved on the board, not in
Arduino Cloud):

| Setting | Default | What it does |
|---|---|---|
| Connected to | MCU serial pins | Or *USB* for a USB printer. |
| Printer UART | SCL/SDA | Or D0/D1, which is also the boot console. |
| Serial speed | 9600 baud | Must match the printer. |
| Image command | ESC K | GS v 0 for the CSN-A2; ESC * and DC2 * for other printers. |
| Feed after card and summary | 22 mm | So the receipt clears the box. 51 mm with the CSN-A2 preset. |
| Vertical scale | 100 % | 70–160 %, for printers whose pictures come out squashed. |
| Print darkness | 0 (the printer's own) | Heat time for CSN-A2 family printers. |
| Flip the whole receipt | on | Which way round the whole receipt comes out. |
| Printer set to Reverse direction | on | Pre-rotates each image line for the RS PRO's Reverse mode (ESC K only). |
| Print speed | 10 mm/s | Paces image data; 0 relies on the busy line alone. |
| Busy (CTS) pin | not used | The pin wired to the printer's CTS, and whether busy is high. |
| Scroll line text size | 10 px | 9–13 px. |
| ESC * band spacing | 24 | Only for printers that use ESC *. |

### Buttons

Wire each button between a pin and **GND**; the sketch uses the internal pull-ups,
and a pin with nothing connected never triggers. The printed base has holes for four.
Both the pins and what each button does are settings, in the wizard's **Buttons** step
and the debug page's **Buttons** group:

| Button | Default pin | Default action |
|---|---|---|
| 1 | **D2** | Print the bird card |
| 2 | **D3** | Print the daily summary |
| 3 | not used | Print the other BirdBox's bird card |
| 4 | not used | Print the other BirdBox's daily summary |

Actions: bird card, daily summary, scroll line, the other BirdBox's card, summary or
scroll line, test the bird (out, song, in), play the last bird's song, or nothing.
Any free digital pin (D2–D13) or analog pin (A0–A5) works. D9 belongs to the servo
(by default), SCL/SDA to the printer, and D0/D1 to the MCU console. A pin already in use
is refused with the name of what has it. Set a button's pin to *Not used* to turn it
off.

A press counts when the button is let go, and only if it was held for less than
`button_long_press_s` (2 s by default), so a long hold or a stuck button never prints.

**Hold to switch.** Holding a button for `button_long_press_s` switches the song or
the bird on or off instead, as soon as the time is up (no need to let go). The box shows which way it went:

- **Song:** a rising C major arpeggio for on, a falling C minor one for off.
- **Bird:** it peeks out of the hole and straight back for on, and twitches twice
  without leaving the box for off. It only does this when it's in and at rest, so it
  never gets in the way of a detection.

The change is saved and sent to the Cloud dashboard like any other setting. What a
held button switches is its own setting (`button1_hold_action` to `button4_hold_action`,
set on the debug page or in the wizard's Buttons step, next to what a press does). By
default buttons 1 and 2 are for this BirdBox's birds and 3 and 4 for the other BirdBox's,
with the left button of each pair for the song and the right one for the bird:

| Hold | Default | Switches | Setting it flips |
|---|---|---|---|
| Button 1 (left) | `birdsong` | This BirdBox's birdsong | `birdsong_enabled` |
| Button 2 (right) | `servo` | This BirdBox's bird moving | `servo_enabled` |
| Button 3 (left) | `birdsong_cloud` | The other BirdBox's birdsong (Both mode) | `cloud_birdsong_enabled` |
| Button 4 (right) | `servo_cloud` | The other BirdBox's bird moving (Both mode) | `cloud_servo_enabled` |

Any button can be set to any of those four, or to `none` (a hold does nothing).

In *Another BirdBox* mode its birds are this unit's own, so a `_cloud` hold switches the
same as the matching this-BirdBox one. Holds don't wait for the buttons' rest or for the printer.

**No internet.** Buttons 3 and 4 are about the other BirdBox, whose birds only arrive
over the internet. The app checks every 15 s that it can reach Arduino Cloud; when it
can't, pressing or holding button 3 or 4 sounds two low buzzes first. The button
still does its job, from the birds received before.

After a press is acted on, all the buttons rest for `button_cooldown_s` (15 s by
default, and never less), and they're also ignored while a receipt is still going to
the printer: pressing again and again would stack receipts up back to back, which can
garble a print. Both are in the wizard's Buttons step and the debug page's Buttons
group. Ignored presses are logged with the reason.

## Debug web UI

<img src="docs/images/v3/debug-top.png" alt="The top of the BirdBox debug page: the setup card, the Wi-Fi card, and a card for the BirdBox being followed with its recent birds" width="560">

Open `http://<board-ip>:7000`. It's on by default; `debug_ui` in Arduino Cloud
switches it off. The page shows:

- **Setup:** a large **Open the setup wizard** button until setup is finished, then
  "Setup complete", or the settings that don't work together, each linked to the
  wizard step that fixes it.
- **Wi-Fi:** status, scan, join, save for later, forget, and the hotspot.
- **The BirdBox being followed** (when Listening follows another one): its last bird,
  today's count and species, its recent birds, and its receipts.
- **Microphone:** device, ALSA volume, live RMS/peak meter with
  clipping warning, level history, and a **3-second recording** you can play back or
  download to check what the mic hears.
- **Model:** the best five candidates from the last window
  (whether or not they cleared the threshold), the score of one watched species
  (`BIRDNET_WATCH_SPECIES`), and whether the last window was muted for birdsong.
- **Settings:** every setting in one place — detection, location, bird box, servo,
  printer, listening and buttons — plus the board-only digital mic boost. Changes
  apply immediately, are saved on the board, and are sent to Arduino Cloud for
  variables your Thing defines. On start-up, the Cloud's value wins for those.
- **Servo:** rail state and In / Out / Test / Stop.
- **Printer:** preview the bird card, daily summary and scroll line exactly as they'd
  print, with their length in mm, and print them; the printer's status; **Printer
  tests** (a plain-text wiring check and a test pattern in each image format); and
  the local LLM's last prompt and reply.
- **Demo scroll:** every N seconds, X times, a random bird pops out, plays its song
  and gets a scroll line, for filming a timelapse. **Random timing** varies each gap
  between 0.3× and 1.7× the interval. Demo birds aren't logged or sent to
  Arduino Cloud.
- **Birdsong:** buzzer status, and buttons to play any predefined song or any species
  by scientific name (works even while `birdsong_enabled` is off).
- **Cloud variables:** every variable the app registers and its current value.

While `debug_ui` is off, the pages and their API answer 503 and do nothing. They have
no login: anyone on your network can move the servo or change settings while they're
on, so switch `debug_ui` off if that matters on your network.

## Tuning detection

- **Implausible species (frogs, tropical birds)?** Turn on `range_filter` with your
  coordinates first. It narrows 6522 classes to the few hundred plausible at your
  location and time of year (Cambridge UK in November → 139 species) and is far more
  selective than raising the threshold.
- **Too few detections?** Lower `min_confidence` towards `0.3`. Below ~0.3 a
  6522-class model starts inventing birds.
- **Cloud flooded during the dawn chorus?** Raise `cooldown_seconds` to 120–300.
- **Calls cut off at window edges?** Set `BIRDNET_OVERLAP_SECONDS` to `1.0`.
- **Quiet mic?** Raise **Digital mic boost** in the debug UI's Settings.

**How `sensitivity` works:** BirdNET's score is `sigmoid(sensitivity × logit)`, so
it changes which detections clear `min_confidence` only when the threshold is not
`0.5`. With a threshold **below** 0.5, a **lower** sensitivity gives more
detections; **above** 0.5, a **higher** sensitivity does. At exactly 0.5 it only
changes the reported confidence.

## Brick Configuration

Set in **App Lab → the app → Brick Configuration** (the `birdnet` brick). These are
read at startup, so restart the app after changing one. Those marked ↻ are only
first-run defaults: once the setting has been changed from the Cloud or the debug
UI, the saved value takes over.

| Variable | Default | What it does |
|---|---|---|
| `BIRDNET_MIC_DEVICE` | `auto` | Which mic to open. `auto` takes the first free one, USB first. Otherwise an index (`0`), an ALSA name (`plughw:CARD=Device,DEV=0`), or `usb:1` / `usb:2` / `jack:1`. |
| `BIRDNET_MIN_CONFIDENCE` ↻ | `0.5` | Starting threshold. |
| `BIRDNET_SENSITIVITY` ↻ | `1.0` | Starting sensitivity. |
| `BIRDNET_COOLDOWN_SECONDS` ↻ | `30` | Starting per-species quiet period. |
| `BIRDNET_LATITUDE` / `BIRDNET_LONGITUDE` ↻ | `0` | Range-filter location used until the Cloud's `range_filter` settings arrive. Both must be non-zero. |
| `BIRDNET_BIRDS_ONLY` | `true` | Drops BirdNET's 13 non-bird classes (Dog, Siren, Engine, Human vocal, Noise…). |
| `BIRDNET_GAIN_DB` ↻ | `0` | Digital boost, 0–30 dB, before analysis. The debug UI's setting overrides it. |
| `BIRDNET_WATCH_SPECIES` | `Eurasian Blackbird` | Common name of one species the debug UI always scores. |
| `BIRDNET_LOCALE` | `en_uk` | Language of `last_species`: `en_us`, `de`, `fr`, `es`, `it`, `nl`, `pt`, `sv`, `fi`… An unknown value falls back to `en_uk`. |
| `BIRDNET_OVERLAP_SECONDS` | `0.0` | Overlap between windows, 0–2.5 s. `1.0` costs 1.5× the CPU. |
| `BIRDNET_THREADS` | `2` | Inference threads, 1–4. Measured: 1 → 351 ms, 2 → 251 ms, 4 → 225 ms per window. |
| `BIRDNET_MODEL_VARIANT` | `FP16` | `FP32` is twice the size and no faster here. Hidden. |
| `BIRDNET_MODEL_DIR` | `/app/models/birdnet` | Model cache. Hidden. |

## Using the Brick on its own

```python
from birdnet import BirdNET
from arduino.app_utils import App

birds = BirdNET(min_confidence=0.6)
birds.on_detection(lambda d: print(d))
birds.on_detect("Eurasian Wren", lambda d: print("wren!"))

App.run()
```

## Earlier versions

BirdBox was built in stages, in a wooden bird box:

- **Stage 1, the listening bird box** ([v1.0](https://github.com/jimbruges/birdbox/releases/tag/v1.0)):
  BirdNET on the board, Arduino Cloud dashboards, the servo bird and the buzzer songs,
  in a real wooden box with a ~60 mm hole cut for the bird, the original linear servo
  assembly screwed inside, and the mic in its printed outdoor holder.
- **Stage 2, printed field notes:** an RS PRO thermal panel printer and two buttons
  set into the box's base ([plan](docs/plan-v2-printer.md)).

The app still runs that build: choose the **RS PRO** printer preset, and wire the
printer to its own supply as in [Other printers](#other-printers). The wooden box's
build photos are in `docs/images/stills/`.

## Licensing

This project's code is licensed under the [Mozilla Public License 2.0](LICENSE).
The 3D print files in `hardware/` are licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). They're adapted from
[Linear servo using SG90 9g servo](https://www.printables.com/model/1566678-linear-servo-using-sg90-9g-servo) by lingeswaran (CC BY): the servo
assembly is a modified version, built into the enclosure's front panel, and the servo
gear is the original part.

The BirdNET model and labels are **not included** in this repository; the Brick
downloads them from the
[BirdNET-Analyzer](https://github.com/birdnet-team/BirdNET-Analyzer) repository on
first run. The BirdNET-Analyzer code is MIT, but the **model weights are
CC BY-NC-SA 4.0** (attribution, non-commercial, share-alike). Educational and
research use is fine; a commercial product or paid service needs a separate
agreement with the Cornell Lab of Ornithology.

Model: Kahl, S., Wood, C.M., Eibl, M., Klinck, H. *BirdNET: A deep learning solution
for avian diversity monitoring.* Ecological Informatics 61 (2021).

Place names from [OpenStreetMap](https://www.openstreetmap.org/copyright) (© OpenStreetMap
contributors, ODbL), through Nominatim.
