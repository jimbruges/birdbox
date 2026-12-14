// SPDX-License-Identifier: MPL-2.0

// BirdBox - MCU side.
//
// Drives an FS90R continuous-rotation servo on a linear rail. A small bird is
// mounted on the rail; when BirdNET hears a bird, it is pushed out of the bird
// box hole, held, and retracted. A Modulino Buzzer plays a simulated song for
// the species once the bird is fully out.
//
// The rail has a hard mechanical stop at each end, about 140 degrees of servo
// rotation apart. An FS90R has no position feedback, so every move simply drives
// towards one stop for the full travel time plus a short overrun, and the stop
// does the rest. That makes position tracking and calibration unnecessary: the
// only number to tune is how long the full travel takes.

#include <Arduino_RouterBridge.h>
#include <Arduino_Modulino.h>
#include <Servo.h>

// The servo's signal pin and direction are settings in the Python app (the setup
// wizard tests both), sent here with servo_set_pin() and servo_set_direction().
int servoPin = 9;

// Trim if the servo creeps when it should be stopped - FS90R units vary.
const int NEUTRAL_US = 1500;
const int MAX_OFFSET_US = 500;  // 500 us off neutral = full speed

// -1 for the printed rail as designed; +1 if it travels the wrong way for your mounting.
int outSign = -1;

// Optional panel buttons, each wired from the pin to GND. Unconnected pins stay
// high through the pull-up and never trigger. Any of D2-D13 or A0-A5 (pins 14-19)
// works. The pins (and what each button
// does) are settings in the Python app, sent here with button_set_pin().
// Buttons 3 and 4 are optional: in the app's "both" listening mode they print the
// other BirdBox's card and summary.
const int BUTTON_COUNT = 4;
int buttonPins[BUTTON_COUNT] = {2, 3, -1, -1};  // -1 = not used
const unsigned long DEBOUNCE_MS = 30;
// A press counts when the button is let go, and only if it was a quick tap: held for
// less than TAP_MAX_MS (and less than the long-press time). Anything held longer
// and let go before the long-press time is an abandoned hold and does nothing, so a
// hold that doesn't quite make it never prints. Holding it longPressMs instead
// latches a hold, once, while the button is still down (the app uses it to switch
// the song or the bird on and off). The app sets it from button_long_press_s with
// button_set_long_press().
unsigned long longPressMs = 2000;
const unsigned long TAP_MAX_MS = 700;
// After a hold, contact bounce or the bird's own movement can briefly open and close
// the button. Pushes this soon after a hold's release belong to the hold.
const unsigned long HOLD_RELEASE_QUIET_MS = 400;

// Optional thermal printer on a hardware UART (3.3 V logic: an RS-232 printer
// needs a MAX3232-style level shifter in between):
// - Serial3 on the SCL/SDA header pins: D21 (SCL, TX) to the printer's RX, D20
//   (SDA, RX) from its TX. Recommended: nothing else uses this UART.
// - Serial1 on D1 (TX) / D0 (RX). This is also the Zephyr console, so the boot
//   banner is printed on every MCU reset.
// The app picks one with printer_begin(baud, port).
arduino::ZephyrSerial* printerPort = &Serial3;
#define PRINTER (*printerPort)
bool printerStarted = false;

// Optional busy line: the printer's CTS output (high = busy, its 3 KB buffer is
// full). When wired to a pin, sending pauses while it's high. -1 = not used.
int printerBusyPin = -1;
int printerBusyLevel = HIGH;  // the level that means busy (MARK = high on a TTL port)

// Without the busy line, sending is paced so the printer never falls behind:
// at most printRate bytes per second (0 = as fast as the baud rate allows).
long printRate = 0;
float printAllowance = 0;
unsigned long printPacedAt = 0;
const float PRINT_BURST = 256;  // bytes that may go out at once

// --- Rail ------------------------------------------------------------------

enum RailState { RAIL_UNKNOWN = 0, RAIL_IN = 1, RAIL_OUT = 2, RAIL_MOVING = 3 };
enum Mode { IDLE, MOVING, PRESENT_HOLD, GESTURE };

Servo servo;
Mode mode = IDLE;
RailState rail = RAIL_UNKNOWN;

int speedPct = 40;
long travelMs = 320;     // stop-to-stop time at full speed, going out
long travelInMs = 0;     // the same going in; 0 = as travelMs (the two directions can run at different speeds)
long overrunMs = 30;     // extra drive into the stop, so it always seats
long holdMs = 500;       // how long the bird stays out (the minimum, with holdForSong)

// With holdForSong, the bird also stays out until the song has finished, plus a
// short buffer. The cap stops a song upload that never completes from holding
// the bird out forever.
bool holdForSong = true;
const unsigned long SONG_HOLD_BUFFER_MS = 300;
const unsigned long MAX_SONG_HOLD_MS = 15000;

int driveDir = 0;        // -1 in, 0 stopped, +1 out
unsigned long moveEndsAt = 0;
unsigned long holdStartedAt = 0;
unsigned long holdEndsAt = 0;
bool presenting = false; // the out move is part of a detection: hold, then retract

void applyDrive(int dir) {
    driveDir = dir;
    if (dir == 0) {
        if (servo.attached()) {
            servo.detach();  // no pulses at all, so it cannot creep or strain the stop
        }
        return;
    }
    if (!servo.attached()) {
        servo.attach(servoPin);
    }
    int offset = (long)MAX_OFFSET_US * speedPct / 100;
    servo.writeMicroseconds(NEUTRAL_US + outSign * dir * offset);
}

// Stop-to-stop time at full speed for one direction (-1 in, +1 out).
long travelFor(int dir) {
    return (dir < 0 && travelInMs > 0) ? travelInMs : travelMs;
}

// Drive towards one stop for the scaled travel time plus the overrun.
void startMove(int dir) {
    mode = MOVING;
    rail = RAIL_MOVING;
    moveEndsAt = millis() + (unsigned long)(travelFor(dir) * 100 / speedPct) + overrunMs;
    applyDrive(dir);
}

// --- Gestures --------------------------------------------------------------
// Short moves that show the bird has been switched on or off from a button: a
// peek out of the hole and back for on, two small twitches that stay inside the
// box for off. Each is a list of timed drives that ends seated against the inner
// stop. Only started from rest with the bird in, so it never fights a detection.

const int MAX_GESTURE_STEPS = 6;
struct GestureStep {
    int dir;           // -1 in, 0 pause, +1 out
    unsigned long ms;
};
GestureStep gesture[MAX_GESTURE_STEPS];
int gestureLength = 0;
int gestureIndex = 0;
unsigned long gestureStepEndsAt = 0;

unsigned long fullMoveMs(int dir) {
    return (unsigned long)(travelFor(dir) * 100 / speedPct) + overrunMs;
}

void startGestureStep(unsigned long now) {
    const GestureStep& g = gesture[gestureIndex];
    gestureStepEndsAt = now + g.ms;
    applyDrive(g.dir);
}

void updateGesture(unsigned long now) {
    if ((long)(now - gestureStepEndsAt) < 0) {
        return;
    }
    if (++gestureIndex >= gestureLength) {
        applyDrive(0);
        mode = IDLE;
        rail = RAIL_IN;  // every gesture ends driving into the inner stop
        return;
    }
    startGestureStep(now);
}

void stopAll() {
    applyDrive(0);
    mode = IDLE;
    presenting = false;
    rail = RAIL_UNKNOWN;  // stopped mid-travel, so neither end is certain
}

// --- Buzzer ----------------------------------------------------------------
// A song is a list of segments, each a sweep from one frequency to another over
// a duration (equal frequencies = a steady note, 0 = a rest). Python sends it in
// chunks because one RPC message is limited to about 256 bytes.

const int MAX_SEGMENTS = 96;
const unsigned long SWEEP_STEP_MS = 10;

struct Segment {
    uint16_t startHz;
    uint16_t endHz;
    uint16_t ms;
};

ModulinoBuzzer buzzer;
bool buzzerFound = false;

Segment song[MAX_SEGMENTS];
int songLength = 0;
int songIndex = -1;           // -1 = not playing
bool songLoading = false;     // between buzzer_clear and buzzer_start / buzzer_arm
bool songArmed = false;       // loaded, waiting for the bird to be fully out
unsigned long songEndedAt = 0;
unsigned long segmentStartedAt = 0;
unsigned long nextStepAt = 0;

bool songBusy() { return songLoading || songArmed || songIndex >= 0; }

void startSegment(unsigned long now);

void startSong(unsigned long now) {
    songArmed = false;
    songIndex = 0;
    startSegment(now);
}

void startSegment(unsigned long now) {
    const Segment& s = song[songIndex];
    segmentStartedAt = now;
    if (s.startHz == 0 || s.startHz == s.endHz) {
        buzzer.tone(s.startHz, s.ms);  // one write covers a rest or a steady note
        nextStepAt = now + s.ms;
    } else {
        buzzer.tone(s.startHz, SWEEP_STEP_MS + 5);
        nextStepAt = now + SWEEP_STEP_MS;
    }
}

void updateSong(unsigned long now) {
    if (songIndex < 0 || now < nextStepAt) {
        return;
    }
    const Segment& s = song[songIndex];
    unsigned long elapsed = now - segmentStartedAt;
    if (elapsed >= s.ms) {
        songIndex++;
        if (songIndex >= songLength) {
            songIndex = -1;
            songEndedAt = now;
            buzzer.tone(0, 10);
            return;
        }
        startSegment(now);
        return;
    }
    // Mid-sweep: step the pitch along the line, overlapping slightly so it never gaps.
    long hz = s.startHz + ((long)s.endHz - s.startHz) * (long)elapsed / s.ms;
    buzzer.tone(hz, SWEEP_STEP_MS + 5);
    nextStepAt = now + SWEEP_STEP_MS;
}

// --- Exposed to Python ---------------------------------------------------
// All registered with provide_safe, so they run between loop() iterations and
// never race the state machine below.

void servo_out() {
    presenting = false;
    startMove(+1);
}

void servo_in() {
    presenting = false;
    startMove(-1);
}

void servo_stop() {
    stopAll();
    songArmed = false;  // no bird coming out, so a waiting song should not fire later
}

// The bird-detection action: out, hold, then back in.
void servo_present() {
    presenting = true;
    startMove(+1);
}

// 1 = peek (switched on), 0 = twitch (switched off). Returns 1 if it started,
// 0 if the bird was busy or not known to be in.
int servo_gesture(int on) {
    if (mode != IDLE || rail != RAIL_IN) {
        return 0;
    }
    unsigned long fullOut = fullMoveMs(+1);
    unsigned long fullIn = fullMoveMs(-1);
    unsigned long nudge = max(40UL, (unsigned long)(travelMs * 100 / speedPct) / 4);
    // The same distance back takes as long as the in direction needs, not the out one.
    unsigned long nudgeIn = nudge * travelFor(-1) / travelMs;
    gestureLength = 0;
    if (on) {
        gesture[gestureLength++] = {+1, fullOut};
        gesture[gestureLength++] = {0, 250};
        gesture[gestureLength++] = {-1, fullIn};
    } else {
        for (int i = 0; i < 2; i++) {
            gesture[gestureLength++] = {+1, nudge};
            gesture[gestureLength++] = {-1, nudgeIn + overrunMs + 20};
        }
        gesture[gestureLength - 1].ms += 60;  // seat it firmly at the end
    }
    gestureIndex = 0;
    mode = GESTURE;
    rail = RAIL_MOVING;
    presenting = false;
    startGestureStep(millis());
    return 1;
}

void servo_set_speed(int pct) { speedPct = constrain(pct, 10, 100); }
void servo_set_travel(int ms) { travelMs = constrain(ms, 50, 3000); }
void servo_set_travel_in(int ms) { travelInMs = ms <= 0 ? 0 : constrain(ms, 50, 3000); }
void servo_set_hold(int ms) { holdMs = constrain(ms, 0, 30000); }
void servo_set_overrun(int ms) { overrunMs = constrain(ms, 0, 1000); }
void servo_set_hold_for_song(int on) { holdForSong = on != 0; }

// PWM-capable header pins (D4 has no timer channel).
bool isServoPin(int pin) {
    return pin >= 2 && pin <= 13 && pin != 4;
}

void servo_set_pin(int pin) {
    if (!isServoPin(pin) || pin == servoPin) {
        return;
    }
    stopAll();           // detaches from the old pin
    servoPin = pin;
}

void servo_set_direction(int sign) {
    outSign = sign >= 0 ? 1 : -1;
}

int servo_state() { return (int)rail; }

void buzzer_clear() {
    songIndex = -1;
    songLength = 0;
    songArmed = false;
    songLoading = buzzerFound;
}

// Append "start,end,ms;start,end,ms;..." segments. Returns the song length so
// far, or -1 if no buzzer was found at startup.
int buzzer_add(String chunk) {
    if (!buzzerFound) {
        return -1;
    }
    int pos = 0;
    while (pos < (int)chunk.length() && songLength < MAX_SEGMENTS) {
        int end = chunk.indexOf(';', pos);
        if (end < 0) end = chunk.length();
        String part = chunk.substring(pos, end);
        int c1 = part.indexOf(',');
        int c2 = part.indexOf(',', c1 + 1);
        if (c1 > 0 && c2 > c1) {
            Segment& s = song[songLength++];
            s.startHz = constrain(part.substring(0, c1).toInt(), 0, 20000);
            s.endHz = constrain(part.substring(c1 + 1, c2).toInt(), 0, 20000);
            s.ms = constrain(part.substring(c2 + 1).toInt(), 1, 5000);
        }
        pos = end + 1;
    }
    return songLength;
}

int buzzer_start() {
    songLoading = false;
    if (!buzzerFound || songLength == 0) {
        return 0;
    }
    startSong(millis());
    return songLength;
}

// Like buzzer_start, but the song waits until the bird is fully out (or starts
// at once if the bird is already out and holding).
int buzzer_arm() {
    songLoading = false;
    if (!buzzerFound || songLength == 0) {
        return 0;
    }
    if (mode == PRESENT_HOLD) {
        startSong(millis());
    } else {
        songArmed = true;
    }
    return songLength;
}

void buzzer_stop() {
    if (songIndex >= 0) {
        songEndedAt = millis();
    }
    songIndex = -1;
    songLoading = false;
    songArmed = false;
    if (buzzerFound) {
        buzzer.tone(0, 10);
    }
}

int buzzer_present() { return buzzerFound ? 1 : 0; }

// --- Lifecycle -----------------------------------------------------------

// --- Buttons ---------------------------------------------------------------
// Presses are latched here and collected by the Python app's 0.5 s poll, so a
// quick press is never missed. A press is latched on release, and only if the
// button went down less than longPressMs before. A hold is latched once, as soon as
// the button has been down for longPressMs; letting go after a hold does nothing.

bool buttonDown[BUTTON_COUNT];
unsigned long buttonChangedAt[BUTTON_COUNT];
unsigned long buttonPressedAt[BUTTON_COUNT];
bool buttonHeld[BUTTON_COUNT];  // this hold has already been latched
bool buttonQuiet[BUTTON_COUNT];                // a hold was just let go: pushes before buttonQuietUntil continue it
unsigned long buttonQuietUntil[BUTTON_COUNT];
int buttonPresses = 0;  // bit n set: button n+1 pressed since the last poll
int buttonHolds = 0;    // bit n set: button n+1 held for longPressMs since the last poll

void button_set_pin(int index, int pin) {
    if (index < 1 || index > BUTTON_COUNT) {
        return;
    }
    // D0/D1 belong to the printer and servoPin to the servo.
    if (pin == 0 || pin == 1 || pin == servoPin || pin > 21) {
        pin = -1;
    }
    buttonPins[index - 1] = pin;
    buttonDown[index - 1] = false;
    buttonHeld[index - 1] = false;
    buttonQuiet[index - 1] = false;
    if (pin >= 0) {
        pinMode(pin, INPUT_PULLUP);
    }
}

void updateButtons(unsigned long now) {
    for (int i = 0; i < BUTTON_COUNT; i++) {
        if (buttonPins[i] < 0) {
            continue;
        }
        bool down = digitalRead(buttonPins[i]) == LOW;
        if (down != buttonDown[i] && now - buttonChangedAt[i] >= DEBOUNCE_MS) {
            buttonDown[i] = down;
            buttonChangedAt[i] = now;
            if (down) {
                buttonPressedAt[i] = now;
                // A push right after a hold let go is the same hold (bounce), not a new tap.
                buttonHeld[i] = buttonQuiet[i] && (long)(now - buttonQuietUntil[i]) < 0;
                buttonQuiet[i] = false;
            } else if (buttonHeld[i]) {
                buttonQuiet[i] = true;
                buttonQuietUntil[i] = now + HOLD_RELEASE_QUIET_MS;
            } else if (now - buttonPressedAt[i] < min(longPressMs, TAP_MAX_MS)) {
                buttonPresses |= 1 << i;
            }
        }
        if (buttonDown[i] && !buttonHeld[i] && now - buttonPressedAt[i] >= longPressMs) {
            buttonHeld[i] = true;
            buttonHolds |= 1 << i;
        }
    }
}

void button_set_long_press(int ms) {
    longPressMs = ms > 0 ? ms : 2000;
}

// Bits 0-3: buttons 1-4 pressed. Bits 4-7: buttons 1-4 held for longPressMs.
int button_presses() {
    int pressed = buttonPresses | (buttonHolds << BUTTON_COUNT);
    buttonPresses = 0;
    buttonHolds = 0;
    return pressed;
}

// For the setup wizard: which free header pins are pulled to GND right now.
// Every candidate gets the internal pull-up, so a button wired from a pin to GND
// reads LOW while it's held. Bit n = pin n: D2-D13, and A0-A5, which this core
// numbers 14-19 (A4 = 18, A5 = 19). The servo pin and D0/D1 are skipped.
int pins_scan() {
    static const int candidates[] = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19};
    int low = 0;
    for (int pin : candidates) {
        if (pin == servoPin || pin == printerBusyPin) {
            continue;
        }
        pinMode(pin, INPUT_PULLUP);
    }
    delayMicroseconds(50);  // let the pull-ups settle
    for (int pin : candidates) {
        if (pin == servoPin || pin == printerBusyPin) {
            continue;
        }
        if (digitalRead(pin) == LOW) {
            low |= 1 << pin;
        }
    }
    return low;
}

// --- Printer -----------------------------------------------------------------
// The Python app renders each receipt and streams the ESC/POS bytes here as
// base64 chunks. They're queued in a ring buffer and drained to the UART from
// loop() as fast as the baud rate allows, so printing never stalls the servo.

const int PRINT_BUFFER_SIZE = 4096;
uint8_t printBuffer[PRINT_BUFFER_SIZE];
int printHead = 0;   // next byte to send
int printCount = 0;  // bytes waiting

int printFree() {
    return PRINT_BUFFER_SIZE - printCount;
}

int b64value(char c) {
    if (c >= 'A' && c <= 'Z') return c - 'A';
    if (c >= 'a' && c <= 'z') return c - 'a' + 26;
    if (c >= '0' && c <= '9') return c - '0' + 52;
    if (c == '+') return 62;
    if (c == '/') return 63;
    return -1;
}

void printer_begin(int baud, int port) {
    if (printerStarted) {
        PRINTER.end();
    }
    printerPort = port == 1 ? &Serial1 : &Serial3;
    PRINTER.begin(baud);
    printerStarted = true;
    printHead = printCount = 0;
}

// Queue one base64 chunk. Returns the free space left, or -1 (nothing queued)
// if the chunk doesn't fit yet; the app waits and sends it again.
int printer_write(String chunk) {
    int bytes = chunk.length() / 4 * 3;
    if (bytes > printFree()) {
        return -1;
    }
    uint32_t acc = 0;
    int bits = 0;
    for (unsigned int i = 0; i < chunk.length(); i++) {
        int v = b64value(chunk[i]);
        if (v < 0) {
            continue;  // '=' padding
        }
        acc = (acc << 6) | v;
        bits += 6;
        if (bits >= 8) {
            bits -= 8;
            printBuffer[(printHead + printCount) % PRINT_BUFFER_SIZE] = (acc >> bits) & 0xFF;
            printCount++;
        }
    }
    return printFree();
}

int printer_free() {
    return printFree();
}

void printer_set_rate(int bytesPerSecond) {
    printRate = bytesPerSecond > 0 ? bytesPerSecond : 0;
    printAllowance = 0;
    printPacedAt = millis();
}

void printer_set_busy_pin(int pin, int busyWhenHigh) {
    if (pin == 0 || pin == 1 || pin == servoPin || pin > 21) {
        pin = -1;
    }
    printerBusyPin = pin;
    printerBusyLevel = busyWhenHigh ? HIGH : LOW;
    if (pin >= 0) {
        pinMode(pin, INPUT);
    }
}

// ESC/POS "transmit status" (DLE EOT 1). Returns the printer's status byte, -1
// if it didn't answer (not connected, or its TX isn't wired to D0), or -2 while
// a print is still going out.
int printer_status() {
    if (!printerStarted) {
        return -1;
    }
    if (printCount > 0) {
        return -2;
    }
    while (PRINTER.available()) {
        PRINTER.read();
    }
    const uint8_t query[] = {0x10, 0x04, 0x01};
    PRINTER.write(query, sizeof(query));
    unsigned long started = millis();
    while (millis() - started < 150) {
        if (PRINTER.available()) {
            return PRINTER.read();
        }
    }
    return -1;
}

// The busy line's level right now: 1 busy, 0 ready, -1 no pin set.
int printer_busy() {
    if (printerBusyPin < 0) {
        return -1;
    }
    return digitalRead(printerBusyPin) == printerBusyLevel ? 1 : 0;
}

void updatePrinter() {
    if (!printerStarted) {
        return;
    }
    if (printerBusyPin >= 0 && digitalRead(printerBusyPin) == printerBusyLevel) {
        return;  // printer buffer full: wait for it to catch up
    }
    // Small runs keep the reaction to the busy line quick.
    int room = min(PRINTER.availableForWrite(), printerBusyPin >= 0 ? 32 : 4096);
    if (printRate > 0) {
        unsigned long now = millis();
        printAllowance = min(PRINT_BURST, printAllowance + (now - printPacedAt) * printRate / 1000.0f);
        printPacedAt = now;
        room = min(room, (int)printAllowance);
        printAllowance -= max(0, min(room, printCount));
    }
    while (room > 0 && printCount > 0) {
        int run = min(min(room, printCount), PRINT_BUFFER_SIZE - printHead);
        PRINTER.write(printBuffer + printHead, run);
        printHead = (printHead + run) % PRINT_BUFFER_SIZE;
        printCount -= run;
        room -= run;
    }
}

void setup() {
    Monitor.begin(115200);

    pinMode(LED_BUILTIN, OUTPUT);
    for (int i = 0; i < BUTTON_COUNT; i++) {
        if (buttonPins[i] >= 0) {
            pinMode(buttonPins[i], INPUT_PULLUP);
        }
    }
    // The app starts the printer UART (printer_begin) once it has read the settings.
    digitalWrite(LED_BUILTIN, HIGH);  // active-low: HIGH is off

    applyDrive(0);

    Modulino.begin(Wire1);
    buzzerFound = buzzer.begin();

    Bridge.begin();
    Bridge.provide_safe("servo_out", servo_out);
    Bridge.provide_safe("servo_in", servo_in);
    Bridge.provide_safe("servo_stop", servo_stop);
    Bridge.provide_safe("servo_present", servo_present);
    Bridge.provide_safe("servo_set_speed", servo_set_speed);
    Bridge.provide_safe("servo_set_travel", servo_set_travel);
    Bridge.provide_safe("servo_set_travel_in", servo_set_travel_in);
    Bridge.provide_safe("servo_set_hold", servo_set_hold);
    Bridge.provide_safe("servo_set_overrun", servo_set_overrun);
    Bridge.provide_safe("servo_set_hold_for_song", servo_set_hold_for_song);
    Bridge.provide_safe("servo_state", servo_state);
    Bridge.provide_safe("servo_gesture", servo_gesture);
    Bridge.provide_safe("servo_set_pin", servo_set_pin);
    Bridge.provide_safe("servo_set_direction", servo_set_direction);
    Bridge.provide_safe("pins_scan", pins_scan);
    Bridge.provide_safe("buzzer_clear", buzzer_clear);
    Bridge.provide_safe("buzzer_add", buzzer_add);
    Bridge.provide_safe("buzzer_start", buzzer_start);
    Bridge.provide_safe("buzzer_arm", buzzer_arm);
    Bridge.provide_safe("buzzer_stop", buzzer_stop);
    Bridge.provide_safe("buzzer_present", buzzer_present);
    Bridge.provide_safe("button_presses", button_presses);
    Bridge.provide_safe("button_set_pin", button_set_pin);
    Bridge.provide_safe("button_set_long_press", button_set_long_press);
    Bridge.provide_safe("printer_begin", printer_begin);
    Bridge.provide_safe("printer_write", printer_write);
    Bridge.provide_safe("printer_free", printer_free);
    Bridge.provide_safe("printer_status", printer_status);
    Bridge.provide_safe("printer_set_busy_pin", printer_set_busy_pin);
    Bridge.provide_safe("printer_set_rate", printer_set_rate);
    Bridge.provide_safe("printer_busy", printer_busy);

    Monitor.println(buzzerFound ? "Buzzer found" : "No Modulino Buzzer found");

    // Seat the rail against the inner stop, so every boot starts from a known end.
    startMove(-1);
    Monitor.println("BirdBox servo ready, retracting");
}

void loop() {
    unsigned long now = millis();

    digitalWrite(LED_BUILTIN, mode == IDLE ? HIGH : LOW);
    updateButtons(now);
    updatePrinter();
    updateSong(now);

    switch (mode) {
        case MOVING:
            if ((long)(now - moveEndsAt) >= 0) {
                int arrivedAt = driveDir;
                applyDrive(0);
                rail = arrivedAt > 0 ? RAIL_OUT : RAIL_IN;
                if (presenting && arrivedAt > 0) {
                    mode = PRESENT_HOLD;
                    holdStartedAt = now;
                    holdEndsAt = now + holdMs;
                    if (songArmed) {
                        startSong(now);  // the bird is out: now it sings
                    }
                } else {
                    mode = IDLE;
                    presenting = false;
                }
            }
            break;

        case PRESENT_HOLD: {
            bool done = (long)(now - holdEndsAt) >= 0;
            if (done && holdForSong) {
                // Stay out while the song plays, then for the buffer after it ends.
                bool songOver = !songBusy() && (long)(now - (songEndedAt + SONG_HOLD_BUFFER_MS)) >= 0;
                done = songOver || now - holdStartedAt >= MAX_SONG_HOLD_MS;
            }
            if (done) {
                presenting = false;
                startMove(-1);
            }
            break;
        }

        case GESTURE:
            updateGesture(now);
            break;

        case IDLE:
            break;
    }
}
