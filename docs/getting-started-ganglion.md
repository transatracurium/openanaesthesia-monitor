# Getting started with an OpenBCI Ganglion (Stages 5 to 7)

**Research use only. Not a medical device.** Use yourself, never a patient, for early tests.

Do Stages 1 to 4 of [getting-started.md](getting-started.md) first (build the CM5, install the system and software, run the self-tests and the fake-EEG dashboard). This page replaces Stages 5 to 7 of that guide for a Ganglion. Everything here was written before the hardware arrived and has **not been tested on a real Ganglion**.

## What is different from the Cyton

| | Cyton | Ganglion |
|---|---|---|
| Channels | 8 | 4 (enough for 2 EEG + 1 ECG) |
| Sampling rate | 250 Hz | 200 Hz (OAM resamples to 128 Hz) |
| Link to the computer | 2.4 GHz radio dongle, serial port `/dev/ttyUSB*` | Bluetooth LE through a BLED112 dongle, serial port `/dev/ttyACM*` |
| Reference | shared reference pin (SRB2) and ground (BIAS) | one REF pin and one driven ground (D_G), set with four switches |
| Packet-loss detection | yes (counter, gap filling) | **no**: see below |
| Low-frequency cut-off | DC-coupled | built-in high-pass at about 0.3 Hz (OAM's own 0.65 Hz filter sits above it) |

**Packet loss is the main limitation.** OAM's loss detector needs a Cyton-style packet counter. The Ganglion's counter works differently, so for this board OAM switches the detector off and prints a warning at start-up. Bluetooth does drop packets. Until a replacement is written, a dropout would not be flagged as invalid, so treat Ganglion recordings as **prototype data only**, and expect a short gap to shift timing silently.

## Stage 5. Connect the Ganglion

Do this with **no electrodes on anyone**.

1. Charge the Ganglion's lithium battery with the supplied charger. Plug the battery into the Ganglion. Keep it on battery only: never power it from a mains-connected supply.
2. Plug the **Ganglion Dongle** (the Bluetooth LE dongle) into a USB port on the IO Board, using the USB 2.0 extension lead if you have one. Keep it away from the Pi's USB 3 ports.
3. Allow serial access (once, then log out and back in):

```
sudo usermod -aG dialout $USER
```

4. Find the dongle's port:

```
ls /dev/ttyACM*
```

**You should see** `/dev/ttyACM0` (or similar). If nothing appears, unplug and replug the dongle and look again.

5. Switch the Ganglion on (its blue LED flashes while it waits for a connection) and run a 30-second test:

```
cd ~/openanaesthesia-monitor
source ~/oam-env/bin/activate
python -m oam.run --board ganglion --port /dev/ttyACM0 --duration 30 --out ~/sessions/ganglion-test
```

BrainFlow searches for the Ganglion automatically; this can take up to about 15 seconds.

**You should see** a start-up warning that packet-loss detection is not available for this board, then the run completes with a line of numbers. If it cannot find the board, check the battery, that the LED is flashing, and that nothing else (a phone, another computer) is already connected to it.

## Stage 6. Electrodes on yourself

The Ganglion has four channels, each with its own pair of input pins, plus **REF** and **D_G** pins and four small switches. OpenBCI's EEG setup page says the switches should be set to **DOWN** for EEG. Check the pin positions and switch settings against OpenBCI's own Ganglion EEG page and the markings on your board before you connect anything: this is the step most likely to go wrong.

| Electrode | Where it goes on you | Plugs into |
|---|---|---|
| Channel 1 (left) | left forehead, about 2 to 3 cm above the eyebrow, in line with the pupil | channel **1** input pin |
| Channel 2 (right) | right forehead, same height | channel **2** input pin |
| Reference | behind the left ear, on the mastoid | **REF** |
| Ground | behind the right ear, on the mastoid | **D_G** (driven ground) |

Prepare the skin, snap each cable onto a pre-gelled electrode before sticking it on, and tie the cables so they do not tug, exactly as in Stage 6 of the main guide. As with the Cyton, this arrangement is for **checking that the system works**: it is not a commercial monitor's strip, so the numbers are not comparable with one.

## Stage 7. First recording and sanity checks

```
cd ~/openanaesthesia-monitor
source ~/oam-env/bin/activate
python -m oam.dashboard --board ganglion --port /dev/ttyACM0 --out ~/sessions/me-ganglion-001
```

Do the same checks as in Stage 7 of the main guide (blinks, jaw clench lighting the 30 to 47 Hz band, mains at 50 Hz, event buttons). Two extra checks for the Ganglion:

| Do this | You should see | What it tells you |
|---|---|---|
| Sit still for 5 minutes | No stretches where the raw trace freezes or repeats | A frozen or repeating stretch suggests a Bluetooth dropout that OAM cannot flag. Note when it happened. |
| Move the dongle 2 metres away, then back | The trace carries on cleanly | Shows how marginal the link is in your room |

Close the window to stop, so that the recording is written correctly.

## Before trusting the numbers

- **Noise.** OpenIBIS-R has fixed thresholds (for example it treats a signal that stays within about 5 microvolts as suppression) and depends on the 30 to 47 Hz band, which is sensitive to amplifier noise. The Ganglion's noise floor has not been measured against these thresholds. Measure it before comparing anything with a Cyton or a commercial monitor.
- **Gaps.** See the packet-loss note at the top.
- **Use.** Learning the software, checking the dashboard and exercising the pipeline: fine. Anything you intend to compare with OpenIBIS or a commercial monitor: use a Cyton.

## Troubleshooting

| What happens | Try this |
|---|---|
| `Permission denied` on `/dev/ttyACM0` | `sudo usermod -aG dialout $USER`, then log out and in |
| No `/dev/ttyACM*` | Replug the dongle; try the other USB port; check it is a BLED112 Ganglion dongle |
| Board not found | Fresh battery; LED flashing; no other device connected to it; stay within a metre or two |
| Disconnects during a run | Move the dongle onto the extension lead and clear of the USB 3 ports; reduce nearby 2.4 GHz traffic |
| Flat or enormous traces | Electrode contact: re-prep the skin; check REF and D_G are connected and the switches are in the EEG position |
