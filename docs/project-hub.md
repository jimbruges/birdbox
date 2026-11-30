# Project Hub write-up: BirdBox v3

This is the full Project Hub page for BirdBox v3, the 3D-printed version. Copy each
section into the matching field of the Project Hub editor. Every image is in this
repository: the paths are relative to `docs/`, so they also show on GitHub. Upload
each one to Project Hub where it appears. Project Hub takes videos as YouTube or
Vimeo links, so the `[VIDEO: …]` placeholders are for your uploads of the reels.

Earlier versions (a wooden box with an RS PRO printer) are summarised at the end
and are still in the repository: stage 1 is the
[v1.0 release](https://github.com/jimbruges/birdbox/releases/tag/v1.0).

---

## Cover image

![Two bird boxes linked through Arduino Cloud: the wooden one listens, the printed one has no microphone](images/v3/cover-4x3.jpg)

`docs/images/v3/cover-4x3.jpg` (1600 × 1200, 4:3). Two more 4:3 versions are with the
video assets (`cover_any43_split.jpg` and `cover_any43_wide.jpg`).

## Title

**BirdBox: A 3D-Printed Bird Box That Names Every Bird It Hears**

## Short description

A 3D-printed bird box with an Arduino UNO Q that identifies birds on-device with
BirdNET, pops out a felt robin, sings the species' song and prints a bird card. Through
Arduino Cloud, a second box with no microphone can play your garden's birds anywhere.

## Tags

`uno-q` · `app-lab` · `birdnet` · `machine-learning` · `edge-ai` · `audio` ·
`arduino-cloud` · `iot` · `servo` · `modulino` · `thermal-printer` · `llm` ·
`3d-printing` · `wildlife`

## Difficulty / time

Intermediate · about 3 hours to wire, assemble and set up, plus printing time for the
eight printed parts

## Components and supplies

Prices are what I paid in the UK in November 2026.

| Qty | Item | Notes |
|---|---|---|
| 1 | Arduino UNO Q (2 GB or 4 GB) | Runs BirdNET, the app and the small LLM |
| 1 | [Arduino Modulino Buzzer](https://www.amazon.co.uk/Arduino-Modulino-ABX00108-Interface-Programmable/dp/B0F8X44555) (ABX00108), with its Qwiic cable | Plays the songs. About £6 |
| 1 | [FS90R continuous-rotation micro servo](https://www.amazon.co.uk/DIYmalls-Feetech-Continuous-Rotation-Microbit/dp/B092VN3MTX) | Pushes the bird out. Pack of 2, about £14 |
| 1 | [CSN-A2 mini thermal receipt printer](https://thepihut.com/products/mini-thermal-receipt-printer) (The Pi Hut, £44), or the cheaper [embedded 58 mm printer on Amazon](https://www.amazon.co.uk/SHUAIGUO-1-Embedded-Printing-Apparatus-Self-Service/dp/B0DSJ79384/) (about £34) | 58 mm paper, TTL serial. Comes with its power and data cables |
| 1 | 58 mm thermal paper roll | Fits the printer's bay |
| 2–4 | [16 mm panel-mount momentary push buttons](https://thepihut.com/products/16mm-panel-mount-momentary-pushbutton-black) (The Pi Hut, £1.50 each) | 2 for this box's birds, 2 more for another box's |
| 1 | [Anker 332 USB-C hub (5-in-1)](https://www.amazon.co.uk/Anker-Display-MacBook-Thinkpad-Laptops/dp/B0BQLLB61B/) | Powers the UNO Q through its PD-in port and gives the mic a powered port. About £12 |
| 1 | [Anker USB-C to USB-C cable, 60 W](https://www.amazon.co.uk/Anker-Charging-MacBook-Galaxy-Charger-Black/dp/B088NRLMPV/) (pack of 2) | From the charger to the hub |
| 1 | USB-C charger, at least 15 W | The printer runs from the board, so don't use a small 5 W one |
| 1 | [Dupont jumper wire kit](https://www.amazon.co.uk/Yakomon-240pcs-Multicolored-Dupont-Breadboard-MF-MM-FF/dp/B09KR7Z4PF/) (M-F, M-M, F-F) | All the wiring. About £8 |
| 1 | [Felt clip-on robin](https://www.amazon.co.uk/Christmas-Robins-Clip-On-decorations/dp/B00KX0LKTM) | The bird that pops out. About £2 |
| 1 | [Mini USB microphone](https://www.amazon.co.uk/Microphone-RILL-Cancelling-Omnidirectional-Recording/dp/B0HN2GWC96/) (optional) | USB-A. Not needed for a box that plays another box's birds |
| 1 | [AXFEE USB-C extension cable, 2 m](https://www.amazon.co.uk/AXFEE-Extension-Extender-Transfer-MacBook/dp/B0DDY62YDM/) (optional) | Takes the mic outside |
| 1 | USB-C to USB-A adapter (optional) | Only with the mic: it's USB-A, the extension is USB-C |
| — | 3D-printed parts: base, front, two sides, back plate, roof, printer plate, base cover | PLA or PETG. Files in `hardware/` |
| 10 | M3 × 10 countersunk self-tapping screws | Sides to the front and base |
| 8 | M3 × 12 countersunk self-tapping screws | Back plate and roof |
| 8 | M3 × 8 pan-head self-tapping screws | UNO Q and Modulino Buzzer |
| 4 | M3 × 10 pan-head self-tapping screws | Printer plate |
| 2 | Cable ties, up to 4.8 mm wide and 150 mm long | Optional: the hub to the roof's stubs |
| 1 | Wall screw, 4–4.5 mm shank, head up to 9 mm | Hanging the box |

A cheap M3 screw assortment covers all the screws. 3 mm wood screws work in place of
the self-tappers.

## Tools

- 3D printer with a bed of at least 230 mm in one direction (the sides are 227 mm long)
- Screwdriver (a stubby one helps for the side screws)
- Soldering iron, for one wire on each button tab
- Flush cutters, for the supports under the servo rack

## Apps and platforms

- [Arduino App Lab](https://www.arduino.cc/en/software), to install and run the app on the UNO Q
- [Arduino Cloud](https://app.arduino.cc), for the dashboards and to link two boxes
- BirdNET-Analyzer (model weights CC BY-NC-SA 4.0), downloaded by the app
- Arduino LLM brick with Qwen 3.5 0.8B, for the bird card descriptions
- PhyloPic and Wikipedia, for the bird card silhouettes and text

---

## Story

![The printed BirdBox with its felt robin out of the hole](images/v3/v3-box-robin-out.jpg)

[VIDEO: BirdBox v3 reel]

### The idea

Bird-ID apps are great, but you have to be holding your phone at the moment a bird
sings. I wanted a bird box that listens to the garden all day, works out which bird it
heard, and answers: a felt robin pops out of the hole, the box plays that species'
song, and a little thermal printer prints a card about the bird.

The **Arduino UNO Q** does all of it on the board. Its Linux side runs Cornell's
**BirdNET** model in real time, so no audio ever leaves the garden. Its
microcontroller drives the servo, the buzzer, the buttons and the printer. Arduino
App Lab ties the two halves together, and Arduino Cloud gives me a dashboard on my
phone.

This is version 3, and it's the one to build:

- **A printed box made of flat panels** that screw together with M3 screws. The first
  version was a wooden bird box with holes cut where the parts happened to fit, which
  was hard for anyone else to copy.
- **The CSN-A2 thermal printer**, which is cheap and easy to buy, in place of the
  harder-to-find panel printer I used before.
- **A setup wizard** in the browser that tests every part as you go: it finds your
  buttons' pins, flips the servo if the bird goes the wrong way, and tunes the printer.
- **Hear your garden from anywhere.** A box can play the birds another BirdBox hears,
  through Arduino Cloud. That second box needs no microphone, so you can put it at a
  grandparent's house or in the office.

![Two boxes on a window ledge: the wooden one listens to the garden, the printed one has no microphone and plays its birds](images/v3/two-boxes-window.jpg)

### How it works

```
microphone ─► BirdNET brick (Linux) ─► detection ─┬─► Arduino Cloud ─► dashboard, and other BirdBoxes
                                                   ├─► SQLite log ─► receipts ─┐
                                                   └─► Router Bridge ─► MCU ─┬─┴► thermal printer
                                                                             ├─► servo pushes the bird out
                                                                             ├─► buzzer plays the species' song
                                                                             └─◄ buttons
```

1. **Listen.** A custom App Lab brick records the microphone at 48 kHz in 3-second
   windows.
2. **Identify.** Each window goes through BirdNET GLOBAL 6K V2.4 (6,522 classes) with
   LiteRT, in about 225 ms on the UNO Q, about 13× faster than real time. A range
   filter keeps only the species plausible at your location and time of year.
3. **Report.** Detections above a confidence threshold go to Arduino Cloud: species,
   confidence, time and daily counts.
4. **Perform.** The Python app tells the microcontroller over the Router Bridge to push
   the bird out. Once it's out, the Modulino Buzzer plays a song for that species, and
   the bird goes back in when the song ends.
5. **Print.** Every detection is logged. A button press prints a bird card for the last
   bird, or the day's register, and the box can also print a line for every bird.
6. **Share.** Another BirdBox can follow this one through Arduino Cloud and do steps 4
   and 5 for its birds.

### What goes where

![Inside the printed box: UNO Q on the back plate, servo behind the hole, printer in the base](video-v3/stills/inside-bg.png)

![The eight printed panels and the parts each one carries](video-v3/stills/exploded-bg.png)

| Panel | What it carries |
|---|---|
| Base | 2 or 4 push buttons along the front, and the CSN-A2 printer face down in its printer plate. Receipts come out of a slot in the flush cover underneath. |
| Front | The 64 mm bird hole, with the servo's rail built into the back of the wall. The rack prints in place. |
| Right side | The Modulino Buzzer, behind a grille |
| Back plate | The UNO Q, spool posts for spare mic cable, notches for the mic and power cables, and a keyhole for hanging it |
| Roof | Two stubs underneath that can hold the USB-C hub with cable ties |

Assembled, the box is 138 × 232 × 161 mm (W × H × D, roof included).

---

## Step 1: Print the parts

All the print files are in the repository's
[`hardware/`](https://github.com/jimbruges/birdbox/tree/main/hardware) folder, as STL
for printing and STEP for editing.

| Part | File | On the bed | Print it | Supports |
|---|---|---|---|---|
| Base | `birdbox-enclosure-base.stl` | 118 × 132 × 11 mm | bottom down | none |
| Front | `birdbox-enclosure-front.stl` | 118 × 205 × 110 mm | front face down, servo frame up | organic, under the rack only |
| Left side, right side | `birdbox-enclosure-side-left.stl`, `-side-right.stl` | 227 × 135 × 12 mm each | outside face down | none |
| Back plate | `birdbox-enclosure-back.stl` | 124 × 227 × 32 mm | wall side down | none |
| Roof | `birdbox-enclosure-roof.stl` | 138 × 164 × 10 mm | top down, stubs up | none |
| Printer plate | `birdbox-enclosure-printer-plate.stl` | 117 × 84 × 11 mm | top face down | none |
| Base cover | `birdbox-enclosure-cover.stl` | 113 × 64 × 3 mm | top face down | none |

PLA or PETG, 0.2 mm layers, 3 perimeters, 15 % infill. On a 250 × 210 mm bed the base,
printer plate and cover fit on one plate; everything else prints on its own. Print the
back plate in a light colour if you want to use its QR code (step 10).

When the front comes off the printer, clear the supports from under the rack and check
the rack slides freely in its frame. Then try the cover in the base: it should click
shut and pull open from the fingernail notch. If it's stiff, sand its two barbs a
little.

## Step 2: Fit the buttons and the printer to the base

![The base with its four buttons, and the printer face down in its plate](video-v3/stills/base-tray-bg.png)

1. **Buttons.** Push each button up through its hole from underneath and screw its nut
   on inside. Solder a female-to-female jumper wire (cut in half) to each button's
   two tabs, or use 2.8 mm push-on connectors. Join one tab of every button together
   into a single wire: that one goes to GND.
2. **Printer into its plate.** Turn the printer plate so its solid block is at the
   front: the CSN-A2's paper door needs the room at the back to open. Push the printer
   through the plate from underneath and fit its two fixing blocks.
3. **Plate into the base.** Lay the printer face down in the base with its paper slot to
   the front, and screw the plate to the base's four blocks (4 × M3 × 10 pan head).
4. **Paper.** Load a roll now, with the end of the paper through the slot, so you can
   test-print during setup.

![The CSN-A2 clamped into the printer plate, with its cables](images/v3/csn-a2-in-plate.jpg)

The CAD assembly sheets show each of these:
[step 1](assembly/step-01.png), [step 2](assembly/step-02.png) and
[step 3](assembly/step-03.png). All the sheets are in
`docs/assembly/birdbox-v3-assembly.pdf`.

## Step 3: Fit the servo and the bird to the front

![The front panel from behind: the built-in servo frame, rack and gear](video-v3/stills/front-panel-inside-bg.png)

1. Fit the gear to the FS90R's output shaft with the servo's screw.
2. Mount the servo in the frame on the back of the front panel, so the gear meshes
   with the rack.
3. Clip the felt robin to the end of the rack's arm. Retracted, the tip of the arm sits
   just behind the front face.

An FS90R is a continuous-rotation servo: it spins rather than moving to an angle. So the
two ends of the rack's travel are hard stops. The app drives towards one end for a set
time, plus a small overrun, then lets go, so nothing can drift out of calibration and
no switch or encoder is needed. The servo assembly is based on
[Linear servo using SG90 9g servo](https://www.printables.com/model/1566678-linear-servo-using-sg90-9g-servo)
by lingeswaran (CC BY). CAD sheet: [step 5](assembly/step-05.png).

## Step 4: Fit the Modulino Buzzer to the right side

![The right side from inside, with the Modulino Buzzer behind its grille](video-v3/stills/right-side-inside-bg.png)

Screw the Modulino Buzzer to the four standoffs inside the right side (4 × M3 × 8 pan
head) and plug in its Qwiic cable. It sits near the back edge, so the cable to the
UNO Q is short. CAD sheet: [step 6](assembly/step-06.png).

## Step 5: Fit the UNO Q to the back plate

![The back plate from inside: UNO Q on standoffs, spool posts for spare mic cable below](video-v3/stills/back-plate-inside-bg.png)

Screw the UNO Q to the four standoffs (4 × M3 × 8 pan head), components facing you and
its USB-C port on the left. CAD sheet: [step 10](assembly/step-10.png).

## Step 6: Wire everything while it's flat

![Every panel laid out flat and wired to the UNO Q before the box goes together](images/v3/build/01-everything-wired.jpg)

Wire the whole box with the panels lying flat on the bench, as above: it's much easier
than reaching into a finished box. Use jumper wires throughout, and wire with the board
unplugged.

![BirdBox v3 wiring on the UNO Q header](images/v3/wiring-v3.png)

| Part | Wire | UNO Q |
|---|---|---|
| FS90R servo | orange (signal) | **D9** |
| | red (V+) | **3V3** |
| | brown (GND) | **GND** |
| Button 1: print the bird card | one tab | **D2** |
| Button 2: print the daily summary | one tab | **D3** |
| Buttons 3 and 4 (optional): another BirdBox's card and summary | one tab each | any free pin, such as **D4** and **D5** |
| All buttons | the joined tabs | **GND** |
| CSN-A2 printer, data cable | RX (data in) | **SCL** (D21, the MCU's TX) |
| | TX (data out, optional) | **SDA** (D20, the MCU's RX) |
| | GND | **GND** |
| CSN-A2 printer, power cable | VH (red) | **5V** |
| | GND (black) | **GND** (any free one) |
| Modulino Buzzer | Qwiic cable | **Qwiic** socket |

A few things that matter here:

- **The printer has the 5V pin, so the servo goes on 3V3.** It runs a little slower
  there, which the travel time in the wizard allows for. The printer draws a lot of
  current while printing, so power the hub with a charger of at least 15 W. If prints
  fade or the board restarts while printing, give the printer its own 5–9 V, 2 A supply
  and keep its GND joined to the board's.
- **The board's TX goes to the printer's RX.** Go by the labels on the printer's cable,
  not the pin order, which differs between printers.
- **SCL/SDA is a hardware serial port** (Serial3 on the MCU). D0/D1 works too, but it's
  also the board's boot console, so a line of text prints whenever the board starts.
- **Pins are settings, not fixed.** Any button can go on any free digital pin (D2–D13)
  or analog pin (A0–A5), whichever routes better: the wizard finds it when you press
  the button. The wizard also draws this diagram from your own settings.
- **The UNO Q's pins are 3.3 V.** The CSN-A2's serial port is TTL and connects
  directly.

**Power and USB:** the charger plugs into the hub's PD-in port with the USB-C cable, and
the hub's own cable plugs into the UNO Q's USB-C port. The UNO Q's USB-C port only takes
power: it never powers what's plugged into it, so a microphone plugged straight into
the board never appears. The hub powers both. The mic, if you fit one, goes through the
USB-C to USB-A adapter and the extension cable into the hub's USB-C data port, with the
mic outside and the box indoors.

> **Tip:** you can do the software steps (8 to 11) now, while everything is still flat,
> and test each part in the setup wizard before you close the box.

## Step 7: Close up the box

Everything is wired, so the box goes together around it. Use the countersunk screws for
every panel.

**1. Base onto the back plate.** Stand the base against the bottom of the back plate,
buttons to the front, and fit the back plate's two low screws (M3 × 12) into the base.

![The base screwed to the back plate, printer and UNO Q already wired](images/v3/build/02-base-on-back-plate.jpg)

**2. Front panel.** Stand the front panel on the front edge of the base, with the servo
inside. Hold it there while you fit the right side.

![Fitting the front panel](images/v3/build/03-front-panel.jpg)

**3. Hub and cables.** Plug the hub's cable into the UNO Q and put the hub in the top of
the box, under where the roof goes. Lay the mic and power cables in the two notches in
the bottom edge of the back plate (mic on the left) and wind any spare mic cable round
the spool posts. If you want the hub fixed, tie it to the roof's two stubs with cable
ties, Ethernet end to the front, so it lifts out with the roof
([CAD sheet, step 9](assembly/step-09.png)).

![Putting the hub in, with the rack, gear and UNO Q wired below](images/v3/build/04-hub.jpg)

**4. Right side.** Fit the right side, with the Modulino on the inside: three screws
into the front panel's strip and two into the base (M3 × 10).

![Screwing on the right side](images/v3/build/06-right-side.jpg)

**5. Tidy the wires.** With the box lying on its right side, tuck the wires away from
the rack and the printer, and check the robin can slide in and out freely.

![Inside the box before the left side goes on: robin, servo, UNO Q and printer](images/v3/build/07-inside-tidy.jpg)

**6. Left side.** Fit it the same way: three screws into the front strip, two into the
base.

![Screwing on the left side](images/v3/build/08-left-side.jpg)

**7. Roof and back.** Screw the roof onto the rails along the tops of the sides (4 ×
M3 × 12), then fit the back plate's two top screws into the bosses in the sides (2 ×
M3 × 12).

| | |
|---|---|
| ![Screwing on the roof](images/v3/build/09-roof.jpg) | ![The back plate's top screws, beside the keyhole](images/v3/build/10-back-plate-screws.jpg) |

**8. Cover.** Feed the end of the paper through the cover's slot, hook the cover's two
tongues into the base at the front, and swing the back up until its snaps click
([CAD sheet, step 13](assembly/step-13.png)).

![The finished box from the front](images/v3/build/11-finished.jpg)

[VIDEO: timelapse of the build]

## Step 8: Install the app

1. Set up the UNO Q in [Arduino App Lab](https://www.arduino.cc/en/software)
   and connect it to your Wi-Fi.
2. Open a terminal on the board (App Lab's terminal, SSH or `adb shell`) and clone the
   app:

   ```bash
   cd ~/ArduinoApps
   git clone https://github.com/jimbruges/birdbox.git birdbox
   ```

3. It appears under **My Apps** in App Lab. Start it there, or from the terminal:

   ```bash
   arduino-app-cli app start ~/ArduinoApps/birdbox
   ```

The first start downloads about 40 MB (the BirdNET model, its labels and the
range-filter model), so give it a few minutes and an internet connection. After that it
starts from the cache.

## Step 9: Wi-Fi and the setup hotspot (optional)

This lets you move the box to a new house, or change your Wi-Fi password, without
plugging it into a computer. Install the helper once, on the board:

```bash
cd ~/ArduinoApps/birdbox && sudo sh tools/wifi/install.sh
```

From then on, when the box can't find a saved network for a couple of minutes, it
starts an open hotspot called **BirdBox-Setup**. Join it from your phone and a sign-in
page opens on the box's Wi-Fi settings, where you choose your network and enter its
password. With a printer, the box also prints a slip saying what to join. When nobody
uses the hotspot for 5 minutes it tries its saved networks again, so a router that was
off comes back by itself.

The back plate has a QR code that joins the hotspot, with BIRDBOX underneath. Print the
back in a light colour, then wipe a broad dark marker flat across the face: it colours
the raised squares and stays out of the recesses. The code faces the wall once the box
is hung, so scan it during setup.

![The QR code on the back plate, coloured in](../hardware/drawings/7-back-qr.png)

`sudo sh tools/wifi/install.sh --uninstall` removes it all.

## Step 10: Connect to Arduino Cloud

1. In App Lab, go to **Settings → Arduino Cloud → Connect device**, sign in, and wait
   for **Connected**. That creates a Thing for the board.
2. Create an API key at [app.arduino.cc/api-keys](https://app.arduino.cc/api-keys) and
   keep the Client ID and Client Secret for the wizard's Arduino Cloud step. With it,
   the wizard creates the Thing's variables and dashboards for you, and the box can
   follow another BirdBox.

![The BirdBox Pro dashboard](images/dashboard-pro-desktop.png)

The full variable set is 32 variables, which needs the Maker plan or above. On the Free
plan (5 variables per Thing) the wizard creates just the five the **BirdBox Free**
dashboard uses, and every other setting lives on the board, in the wizard and the debug
page. The repository's `docs/arduino-cloud.md` lists every variable if you'd rather add
them by hand.

## Step 11: Run the setup wizard

Open `http://<board-ip>:7000/setup.html` in a browser on the same network (or, after
the Wi-Fi helper is installed, `http://<hostname>.local:7000/setup.html`). The debug
page at `http://<board-ip>:7000` also has a big **Open the setup wizard** button. The
wizard goes step by step, tests the real hardware at each one, and saves as you go, so
keep the box within reach. It works on a phone too.

![The wizard's welcome page](images/v3/wizard/welcome.png)

**Wi-Fi.** Shows the network and signal, and joins another network, or saves one that's
out of range for later.

**Arduino Cloud.** Checks the board is connected and which Thing it's on. Paste the API
key here, choose **Free plan** or **Maker plan or above**, and press **Create them** to
add the variables and the dashboards, named after this Thing so two boxes never share
one.

![The Arduino Cloud step: the board's connection, the API key, and creating the variables](images/v3/wizard/cloud.png)

**Board and power.** Checks the sketch on the MCU is answering, and draws the wiring for
your current settings.

![The Board and power step, with the wiring diagram](images/v3/wizard/board.png)

**Listening.** Choose **This unit's microphone**, **Another BirdBox** (no microphone),
or **Both**. With the mic, clap near it and watch the level jump. For another BirdBox,
pick it from your Things (step 12).

**Buzzer.** Checks the Modulino was found and plays a robin.

**Servo and bird.** Press **Move the bird out** and say what the bird did. If it went
further in, the wizard reverses the direction. Then set the speed and travel time so
the bird reaches each end without straining against it, and press **Test the whole
thing**. With the servo on 3V3, mine ended up at 85 % speed and 690 ms of travel.

![The Servo and bird step](images/v3/wizard/servo.png)

**Buttons.** Press **Find it**, then press and hold the button: the wizard finds the pin
it's wired to. Choose what each button does: print the bird card, the daily summary or a
scroll line, test the bird, play the last song, or the same receipts for another
BirdBox.

![The Buttons step](images/v3/wizard/buttons.png)

**Printer.** Choose **CSN-A2 panel printer**, which sets the image command (GS v 0),
9600 baud and the feed. Then print each test and answer what came out:

1. **Test text** checks the wiring and speed. Nothing at all usually means the wire is
   on the printer's TX rather than RX. Garbled characters mean the speed is wrong: the
   printer's self-test page (hold FEED while powering it on) shows its baud rate.
2. **Test pattern** finds the image command your printer understands.
3. **Feed** sets how far the paper moves after a card so it clears the slot. About 50 mm
   in the printed base (48 mm on mine).
4. **Proportions** prints a 30 mm square: measure it and the wizard corrects pictures
   that come out squashed. Mine needed 136 %.
5. **Darkness** prints six strips at different heat levels: pick the darkest crisp one.
6. **Which way up** turns receipts round if they come out upside down.
7. **Print a bird card** to see the real thing.

![The Printer step](images/v3/wizard/printer.png)

**Location.** Enter your latitude and longitude and turn on **Only species found near
here**. BirdNET then only reports the species plausible where you are at this time of
year, which cuts out most mistakes.

**Finished.** A summary of the whole setup, with anything that doesn't fit together
flagged and linked to the step that fixes it.

![The Finished step: the whole setup and the wiring](images/v3/wizard/done.png)

## Step 12: Hear another garden (optional)

![The Listening step, following another BirdBox](images/v3/wizard/listen.png)

A BirdBox can play the birds another BirdBox hears. The box on my wall listens to the
garden. The printed box has no microphone: it follows the wall box through Arduino
Cloud, and a few seconds after the wall box hears a bird, it pops out its robin, sings
the song and logs the bird. It works anywhere with Wi-Fi.

1. The listening box needs the full variable set (Maker plan), so it publishes its last
   bird and its location.
2. On the other box, open the wizard's **Listening** step, choose **Another BirdBox**, and
   pick the listening box from your Things. This needs the API key from step 10, because
   one Thing can't read another Thing's variables from the device.
3. Or choose **Both**: this box's own birds from its microphone, plus the other box's
   birds kept apart, with their own cards and daily summary on buttons 3 and 4.

The receiving box checks every 5 seconds. Its receipts start with a black band saying
which box heard the bird, how far away it is, and roughly where (the place name comes
from OpenStreetMap, looked up once and cached).

![A bird card from another BirdBox, with the FROM band](images/v3/receipt-from-another-birdbox.png)

The debug page shows the box you're following, its last bird and its recent birds, with
a preview of each of its receipts.

![The debug page following another BirdBox](images/v3/debug-top.png)

## Step 13: Hang it up

Put a screw in the wall, leaving the head 3–4 mm proud, and drop the box onto it through
the keyhole in the back plate. Mount the microphone (if you have one) outside, somewhere
sheltered from rain and wind, and run its extension cable in to the box.

![The back of the box: keyhole and cable notches](video-v3/stills/back-bg.png)

**Changing the paper:** pull the back edge of the cover down at the notch until its snaps
let go, slide it back off its tongues, open the printer's door and drop in a new roll.
Close the door with the end of the paper sticking out, feed it through the cover's slot,
and clip the cover back on.

---

## Using it

### What it prints

| Bird card (button 1) | Scroll | Daily register (button 2) |
|---|---|---|
| ![Bird card](images/receipts/bird-card.png) | ![Scroll lines](images/receipts/scroll.png) | ![Daily register](images/receipts/daily-summary-example.png) |
| about 38 mm | 1.6 mm a line | about 36 mm |

The receipts are styled like an old encyclopaedia: inverted headwords ("ROBIN,
EUROPEAN"), italic scientific names and serif type.

- **Bird card.** The last species heard: its name, when, how sure BirdNET was, and how
  many times today and in total. Optionally a silhouette from
  [PhyloPic](https://www.phylopic.org/), a short encyclopaedia entry, and a
  **Vocalisation Chart** of the buzzer's song as pitch against time.
- **Scroll.** With *Print a line for every detection* on, each bird gets one line with
  no gap between lines, so the paper builds up into a list of the day's birds.
- **Daily register.** The day's detections and species, the top five, and activity over
  the last 24 hours. It can also print by itself at a set hour.

Silhouettes and descriptions are fetched the first time a species is heard and cached,
so a button press prints straight away.

### Encyclopaedia entries from a local LLM

The card's entry is written on the board by the Arduino LLM brick (Qwen 3.5 0.8B). It's
given the introduction of the species' Wikipedia article and asked to condense it into
two sentences, adding nothing. Each reply is checked against that text and rejected if
it uses words the source doesn't contain; the card then uses the article's first
sentence instead. An entry takes 30–100 s, so each species keeps one cached entry and a
new one is written for next time, focusing on something else (plumage, range, food or
behaviour). The model needs about 480 MB of RAM, which fits alongside BirdNET on a 2 GB
UNO Q.

### Birdsong on a buzzer

A piezo plays one pitch at a time, so each song is a list of pitch sweeps, played in
10 ms steps. They're approximations, not recordings. 70 UK species have a predefined
song; a species in the same genus borrows its relative's, re-pitched and re-timed; and
any other species gets one generated from its scientific name, so it always sounds the
same. A box that plays birdsong next to a microphone listening for birdsong would
detect itself, so the app ignores any audio window that overlaps its own song.

### The dashboard and the debug page

Everything can be tuned from the Arduino Cloud dashboard or the debug page at
`http://<board-ip>:7000`: the confidence threshold, a quiet period per species, the
range filter, servo timing, birdsong, and what gets printed. A Messenger widget on the
dashboard takes commands such as `test`, `out`, `in` and `card`. The debug page also has
a live microphone meter, a 3-second test recording, BirdNET's top five guesses for
every window, receipt previews and printer tests.

---

## Tips

- **Turn on the range filter.** It narrows 6,522 classes to the few hundred plausible
  at your location and time of year, and it's far more selective than raising the
  threshold. Latitude comes first: Cambridge, UK is `52.2053, 0.1218`.
- **Raise the per-species cooldown** during the dawn chorus, so one bird calling over
  and over doesn't flood your dashboard or your scroll.
- **Too few detections?** Lower the confidence threshold towards 0.3. Below that, a
  6,522-class model starts inventing birds.
- **Board restarts while printing?** Use a stronger charger, or give the printer its
  own supply.
- **The wizard's Finished page and the debug page list anything that doesn't fit
  together,** such as a button set to print with printing off, or two parts on one pin.

## What I learned

- **Split big prints into flat panels.** My first printed box had a one-piece body: a
  long, risky print that failed, and you could barely reach inside to screw anything
  to the walls. Flat panels print quickly without supports, a failure costs one panel,
  and you can fit and wire everything while it lies flat on the bench.
- **Merge the parts that don't need to come apart.** The servo frame used to be a
  separate print screwed behind a thick wooden front. Built into the front panel, it
  saved a print, the screws and the collar.
- **Model what goes inside, not just the box.** The FreeCAD script that makes the parts
  also builds rough models of everything inside, and checks them against the panels and
  each other. It caught clashes with the printer's plugs, the hub's plugs and the
  jumper wires before anything was printed.

![Side section of the enclosure, with every part and its clearances](../hardware/drawings/1-side-section.png)

### Make it fit your parts

Every size is a parameter at the top of `hardware/birdbox-enclosure.py`, a FreeCAD
script. Change one, rebuild, and it rewrites the STL and STEP files and runs the fit
check again:

```bash
/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd hardware/birdbox-enclosure.py
```

The ones worth checking against your own parts: `PR_SLOT` (where your printer's paper
comes out), `BUTTONS` (2 or 4), `COVER_CATCH` (`"magnet"` if the snaps wear loose) and
`W`, the width, if your printer's fixing blocks stick out further. The back plate's QR
code was added in SolidCraft on top of the script's plate
(`hardware/birdbox-enclosure-back.sc`).

## Earlier versions

BirdBox started as a real wooden bird box, with a second hole cut for the robin, the
servo rail screwed inside, and an RS PRO panel printer (an SPRT SP-RMD9, on its own
supply) set into the base. The app still supports that build: the wizard's printer step
has an **RS PRO** preset, and the repository's README covers its wiring. The wooden box
was hard for anyone else to copy, which is what version 3 fixes.

| | |
|---|---|
| ![The wooden BirdBox with the felt robin](images/stills/10_final_front_robin.jpg) | ![The wooden box installed by a window](images/stills/14_installed_robin_out.jpg) |

## What's next

- A solar panel and battery for an off-grid box
- Comparing seasons from the detection log
- More predefined songs

## Credits and licence

- **BirdNET** by the K. Lisa Yang Center for Conservation Bioacoustics at the Cornell
  Lab of Ornithology and Chemnitz University of Technology. The model weights are
  CC BY-NC-SA 4.0 (non-commercial). Kahl, S. et al., *BirdNET: A deep learning
  solution for avian diversity monitoring*, Ecological Informatics 61 (2021).
- **Linear servo assembly and servo gear** based on
  [Linear servo using SG90 9g servo](https://www.printables.com/model/1566678-linear-servo-using-sg90-9g-servo)
  by lingeswaran (CC BY). Its frame is built into the enclosure's front panel.
- **Bird silhouettes** from [PhyloPic](https://www.phylopic.org/), credited on each
  card with their artist and licence. **Descriptions** after Wikipedia, CC BY-SA.
  **Place names** from OpenStreetMap's Nominatim.
- This project's code: Mozilla Public License 2.0. 3D print files: CC BY 4.0.

---

## Code

Link the repository: <https://github.com/jimbruges/birdbox>

## CAD

Attach the eight `hardware/birdbox-enclosure-*.step` files and
`docs/assembly/birdbox-v3-assembly.pdf`, or link the
[`hardware/`](https://github.com/jimbruges/birdbox/tree/main/hardware) folder.

## Schematics

Upload `docs/images/v3/wiring-v3.png`: servo on D9 / 3V3 / GND, buttons on D2–D5 with
a shared GND, CSN-A2 on SCL/SDA with its power on 5V, and the Modulino Buzzer on Qwiic.
