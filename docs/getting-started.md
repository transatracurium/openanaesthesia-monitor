# Getting started: from parcels to a first recording

**Research use only. Not a medical device.** The first time you put electrodes on anyone, it should be yourself, never a patient. Connecting this to patients needs an approved research and ethics framework.

This guide assumes you can follow Linux instructions but have not written programs. Every command is meant to be copied exactly. Text in `code style` is typed into a terminal. Where something should happen, the guide says **You should see**. If it does not, stop and use the [troubleshooting table](#troubleshooting) at the end, then ask for help with the exact message on the screen.

The guide is in stages. Do not move on until the stage works.

| Stage | What you need | Hardware? |
|---|---|---|
| 1. Check the parcels | the parts | no |
| 2. Build the CM5 and install the system | CM5, IO Board, a second computer | no |
| 3. Install the OAM software and test it | the CM5 on the internet | no |
| 4. Run the dashboard with fake EEG | the CM5 and your screen | no |
| 5. Connect the Cyton and check the radio link | Cyton, dongle | yes |
| 6. Put electrodes on yourself | electrodes, cables | yes |
| 7. First recording and sanity checks | everything | yes |

Stages 1 to 4 can be done before the Cyton arrives, using the fake-EEG source built into the software.

## Stage 1. Check the parcels

Compare what arrived with the shopping list (CM5, IO Board, cooler, power supply, microSD card, optional SSD and cables). For the Cyton box, check for: the Cyton board, the USB dongle, and a battery (a lithium pack with charger, or an AA holder; the box contents have varied). Charge the battery or buy four AA cells now.

Do not power anything on yet.

## Stage 2. Build the CM5 and install the system

This guide assumes a **Raspberry Pi Compute Module 5 on the official CM5 IO Board**, with your own screen, keyboard and mouse. If your module has onboard eMMC storage rather than being a "Lite", see 2b. If your carrier board is not the official IO Board, the steps differ (sockets, power input, where the SSD goes): tell me which one and I will adjust this stage.

### 2a. Assemble

Do this on a clean, dry table with nothing plugged in. Handle the module by its edges. Follow the instructions that came with each part; the usual order is:

1. Press the CM5 firmly onto the IO Board's two connectors on the underside until it sits flat, and secure it with the fixing screws if the board has them.
2. Fit the **passive cooler** on top of the CM5 (the thermal pad goes against the chip).
3. If you bought the SSD, slide it into the IO Board's **M.2 slot** at a slight angle, press it down and fasten it with the small screw at the far end. Check that the drive's length matches the slot's mounting holes.
4. Do not connect power yet.

### 2b. Put the operating system on the storage

You need another computer (Windows, Mac or Linux) for this stage.

1. On the other computer, download and install **Raspberry Pi Imager** from raspberrypi.com/software.
2. Open it. Choose **Raspberry Pi 5** as the device (the CM5 uses the same choice) and **Raspberry Pi OS (64-bit)** as the operating system.
3. When it offers to customise, choose **Edit settings** and set: a hostname (for example `oam`), a username and password you will remember, and tick **Enable SSH**. Leave WiFi blank: this module uses an Ethernet cable.

**If you have a Lite module (no eMMC):** choose your microSD card as the storage, write it, then put the card into the IO Board's microSD slot.

**If your module has eMMC:** the eMMC has to be made visible to the other computer first. The usual method is: with the IO Board unplugged, fit the jumper on the pins marked **nRPIBOOT** (see the IO Board's markings and Raspberry Pi's CM5 documentation), connect the IO Board's USB-C data socket to the other computer, power the board, and run Raspberry Pi's `rpiboot` tool on the other computer. The eMMC then appears as a drive that Imager can write to. Remove the jumper afterwards. I have not checked these details against the current documentation, so follow Raspberry Pi's own "Compute Module 5 getting started" page if anything differs.

### 2c. First boot

1. Connect your screen to an HDMI socket on the IO Board, the keyboard and mouse to USB, and an Ethernet cable to your router. Plug in the power supply last.
2. **You should see** the board boot to a desktop within a minute or two. If the screen stays black, try the other HDMI socket.
3. Open a terminal (the black icon `>_` in the top bar).
4. Update everything. This takes some minutes:

```
sudo apt update
sudo apt full-upgrade -y
sudo reboot
```

### 2d. Optional: move the system to the SSD

Skip this if you did not fit an SSD. Otherwise: open the menu, choose **Accessories, SD Card Copier**, copy from the microSD card to the NVMe drive, and tick the option to make the new drive bootable if it offers one. Then open a terminal and run `sudo raspi-config`, choose **Advanced Options, Boot Order**, and pick **NVMe/USB Boot**. Shut down, remove the microSD card, and power on again. **You should see** the same desktop, now booting from the SSD. If it does not boot, put the microSD card back in: nothing is lost.

## Stage 3. Install the OAM software and test it

In a terminal on the Pi.

### 3a. Install the tools OAM needs

```
sudo apt install -y git gh sqlite3 python3-venv python3-pip python3-numpy python3-scipy python3-matplotlib python3-pyqt6 python3-pyqtgraph
```

### 3b. Make a private Python workspace

This keeps OAM's packages separate from the system's.

```
python3 -m venv --system-site-packages ~/oam-env
source ~/oam-env/bin/activate
pip install brainflow pyedflib pytest
```

**You should see** your prompt start with `(oam-env)`. **Every time you open a new terminal, run `source ~/oam-env/bin/activate` first.**

### 3c. Download the OAM code from GitHub

The repository is private, so the Pi has to sign in to GitHub once.

```
gh auth login
gh auth setup-git
```

For `gh auth login`, choose: **GitHub.com**, then **HTTPS**, then **Yes** to authenticate Git, then **Login with a web browser**. It shows an 8-character code: open the web address it gives, type the code, and approve. Then:

```
git clone https://github.com/transatracurium/openanaesthesia-monitor.git ~/openanaesthesia-monitor
cd ~/openanaesthesia-monitor
```

### 3d. Run the self-tests

```
python -m pytest -q
```

**You should see** a line like `35 passed, 1 skipped` (the exact numbers vary). Skipped tests are fine. If you see the word **failed**, stop and copy the whole output to get help.

### 3e. A first run with fake data and no hardware

```
python -m oam.run --board synthetic --duration 400 --out ~/sessions/demo
```

**You should see** some log lines and, after a few seconds, a line of numbers ending the run. Then:

```
ls ~/sessions/demo
```

**You should see** `oam.db` and a raw recording (`raw.edf`, or a folder `raw_chunks`).

## Stage 4. The dashboard with fake EEG

```
python -m oam.dashboard --board synthetic --realtime --out ~/sessions/demo2
```

**You should see** a window with a dark red banner (RESEARCH USE ONLY), and for each of two channels: a big number tile, a coloured DSA (the rolling spectrum picture), a trend line, and the raw EEG. The synthetic recording runs as awake, then sedated, then general anaesthesia, in real time, so the DSA changes over the first minutes.

- For the first **two minutes** the tile says `INVALID`. That is the warm-up period, and it is correct. Values are never hidden or made up: they are marked invalid.
- The two dashed lines on the DSA mark 30 and 47 Hz, the band that drives the index.
- The buttons along the bottom (Induction, Intubation, and so on) record an event with a time stamp. Press one and the label next to the buttons updates.
- Close the window to stop.

**This window has not yet been tested on a real screen.** If it fails to open, shows an error, or looks wrong, take a photo or screenshot and copy any text from the terminal, and ask for help. Meanwhile, everything else in this guide works without the dashboard: `python -m oam.run` records and calculates with no window.

To test the BrainFlow library without the Cyton, using its own fake board:

```
python -m oam.run --board bf-synthetic --duration 30 --out ~/sessions/bf-test
```

**You should see** it run for 30 seconds without errors.

## Stage 5. Connect the Cyton and check the radio link

Do this with **no electrodes on anyone**.

1. **Power the Cyton from its battery only.** Insert or connect the battery as the Cyton's instructions show. Never connect a wall adapter to it.
2. On the Cyton, slide the small switch to **PC** (not OFF, not BLE). The board's LED should light.
3. Plug the **USB dongle** into the **USB 2.0 extension lead**, and the lead into a USB port on the IO Board (a USB 2 one if the board has both). If the dongle has a small switch, put it in the **GPIO6** position (the other position is for updating firmware). Check this against OpenBCI's own getting-started page for your board, because dongles have varied.
4. Give the Pi permission to use serial devices. Run this once, then **log out and back in** (or reboot):

```
sudo usermod -aG dialout $USER
```

5. Find the dongle's name:

```
ls /dev/ttyUSB*
```

**You should see** `/dev/ttyUSB0` (or `ttyUSB1`). If nothing is listed, unplug the dongle, run `ls /dev/ttyUSB*` again, plug it back in, and run it once more: the name that appears is yours.

6. Run a 30-second test using the name you found:

```
cd ~/openanaesthesia-monitor
source ~/oam-env/bin/activate
python -m oam.run --board cyton --port /dev/ttyUSB0 --duration 30 --out ~/sessions/cyton-test
```

**You should see** log lines with no red errors, and at the end a line of numbers. In that line, `'lost': 0` (or a very small number) means the radio link is clean. If `lost` is large, move the dongle further from the Pi on its extension lead and away from the screen and the power supply.

**This is the first time the code has talked to a real Cyton.** If it errors, copy the whole message and ask for help.

## Stage 6. Electrodes on yourself

Use yourself, a healthy adult, for all early tests. Keep the Cyton on its battery. Stop immediately if anything is uncomfortable.

### Parts of the Cyton you need

The Cyton has two rows of pins. Each EEG channel uses a pin on the **bottom row**, labelled `N1P`, `N2P` and so on, for the active electrode. Two more bottom-row pins are shared: **SRB2** (the reference) and **BIAS** (the ground that cancels noise). Check against OpenBCI's EEG setup page and the markings printed on your board, because this is the step most likely to go wrong.

### The simple first montage

| Electrode | Where it goes on you | Plugs into |
|---|---|---|
| Channel 1 (left) | left forehead, about 2 to 3 cm above the eyebrow, in line with the pupil | pin **N1P** |
| Channel 2 (right) | right forehead, same height | pin **N2P** |
| Reference | behind the left ear, on the bony bump (mastoid) | pin **SRB2** |
| Ground | behind the right ear, on the mastoid | pin **BIAS** |

OAM measures each channel against the reference. This simple layout is for **checking that the system works**. It is not the same arrangement as a commercial depth monitor's strip, so the numbers it gives are not comparable with one, and they change with the electrode positions.

### Putting them on

1. Clean each spot with an alcohol wipe, then rub gently with a little skin-prep gel until the skin is slightly pink. Wipe dry.
2. Snap each cable onto a pre-gelled electrode **before** sticking it on.
3. Stick them on, press firmly, and plug each cable into the right Cyton pin.
4. Tie the cables so they do not tug on the electrodes.

## Stage 7. First recording and sanity checks

Sit still with the screen in front of you. Run:

```
cd ~/openanaesthesia-monitor
source ~/oam-env/bin/activate
python -m oam.dashboard --board cyton --port /dev/ttyUSB0 --out ~/sessions/me-001
```

Use your own name for the folder if you like. Do these checks in order, each for about 20 seconds:

| Do this | You should see | What it tells you |
|---|---|---|
| Sit still, eyes open | Raw EEG a few tens of microvolts tall, wobbling. The tile says `INVALID` for 2 minutes. | The warm-up works. |
| Blink hard three times | Big slow bumps on both raw traces | Frontal electrodes are picking up eye movement, as expected |
| Clench your jaw | The DSA lights up red and yellow in the top band (30 to 47 Hz), and later the index tile jumps | **Muscle activity gets into the index.** This is why OAM shows the DSA beside the number. |
| Relax, eyes closed | The 30 to 47 Hz band calms down | Muscle activity was the cause |
| Tap the Incision button once | The label beside the buttons updates | Events are recorded |
| Look at the top edge of the DSA (50 Hz) | A bright line there means mains pickup | Move mains cables and chargers away, re-press the electrodes, keep cables still |

A flat line, or enormous slow drifts, almost always means a poor electrode contact. Press the electrode, clean the skin again, or replace it.

Close the window to stop. **Recordings are only written correctly if you close the window or press Ctrl-C**, so do not just pull the power.

### Look at what was recorded

```
ls ~/sessions/me-001
sqlite3 ~/sessions/me-001/oam.db "select count(*) from openibis;"
sqlite3 ~/sessions/me-001/oam.db "select code, t_stream_s from events;"
```

`oam.db` holds every calculated value and event. The raw EEG is in `raw.edf`, a standard format you can open in free EEG viewers such as EDFbrowser. To review a recording with the same displays as the live dashboard, and a time slider, run `python -m oam.replay ~/sessions/me-001`. It shows the values stored at the time (it does not recalculate them) and draws the DSA from the recorded raw EEG. On a machine without a display, `python -m oam.replay ~/sessions/me-001 --png review.png --t 120` writes one picture. Like the dashboard, the interactive window has not yet been tested on a real screen.

## Everyday use

Each time you want to run it:

```
cd ~/openanaesthesia-monitor
source ~/oam-env/bin/activate
python -m oam.dashboard --board cyton --port /dev/ttyUSB0 --out ~/sessions/NAME
```

Use a new folder name each time: running into an existing folder mixes two recordings.

To get the newest software:

```
cd ~/openanaesthesia-monitor
git pull
python -m pytest -q
```

Back up `~/sessions` regularly (a USB stick is fine), and never store anything that identifies a person in a folder name.

## Troubleshooting

| What happens | Try this |
|---|---|
| `command not found` for `python` | You forgot `source ~/oam-env/bin/activate` |
| `ModuleNotFoundError` for brainflow, pyedflib or pyqtgraph | Activate the workspace, then `pip install brainflow pyedflib` (and for the dashboard `sudo apt install python3-pyqt6 python3-pyqtgraph`) |
| `pip` refuses with "externally managed environment" | You are outside the workspace: run `source ~/oam-env/bin/activate` |
| `Permission denied` on `/dev/ttyUSB0` | Run `sudo usermod -aG dialout $USER`, then log out and in |
| No `/dev/ttyUSB*` appears | Try another USB port or the extension lead; check the dongle switch position; try the dongle on another computer |
| Cyton run says it cannot prepare the session | Cyton switch not on **PC**, flat battery, wrong port name, or dongle switch in the wrong position |
| Lots of `lost` samples, or log lines about lost samples | Move the dongle away on its lead; keep the Cyton within a metre or two; fresh battery |
| A log warning says the packet counter does not step by 1 | Expected if you ever use a Cyton with a Daisy board: gap filling turns itself off. Not an error with a plain Cyton |
| Dashboard does not open or looks broken | It has not been tested on a screen yet: send the terminal text and a screenshot |
| Tiles say `INVALID` | Normal for the first 2 minutes, after dropped data, and after a large artefact. It is meant to be visible |
| Index looks odd or jumps | Check the DSA for muscle (30 to 47 Hz) and mains (50 Hz) before believing the number |

## Safety rules

- Research use only. Not a medical device. Do not use it to make decisions about anyone's care.
- Use only yourself for early tests. Applying electrodes to patients needs ethics approval and local governance sign-off first.
- Keep the Cyton on its battery. Never connect it to mains power or wire anything from a mains-powered device to the electrodes.
- Do not put electrodes or the Cyton on anyone while a defibrillator or diathermy is in use.
- Stop and remove the electrodes if the skin becomes irritated.
