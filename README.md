[![Downloads](https://img.shields.io/github/downloads/elrioesrio/AllMakes-Free/total?label=downloads&v=2)](https://github.com/elrioesrio/AllMakes-Free/releases/latest)
# AllMakesFree

**Free, open-source, read-only diagnostics for Dodge, Ram, Chrysler and Jeep, 1994 to 2026: cars, minivans, SUVs, vans and pickups, gas and diesel.**

| Brand | Models |
|---|---|
| **Ram** | 1500, 2500, 3500 (every generation, 1994 on), 1500 Classic, Dakota (2011), ProMaster, ProMaster City |
| **Dodge** | Ram pickups (to 2010), Dakota, Ram Van, Neon / SRT-4, Caliber, Dart, Stratus, Avenger, Intrepid, Charger, Challenger, Magnum, Viper, Caravan, Grand Caravan, Journey, Nitro, Durango, Hornet |
| **Chrysler** | Town & Country, Voyager, Pacifica, Concorde, LHS, 300M, 300, Cirrus, Sebring, 200, PT Cruiser, Aspen |
| **Jeep** | Wrangler, Cherokee, Grand Cherokee, Liberty, Commander, Compass, Patriot, Renegade, Gladiator, Wagoneer, Grand Wagoneer |

Engines: Magnum V6/V8, PowerTech, HEMI (5.7, 6.1, 6.4, supercharged 6.2), Pentastar, Hurricane, AMC 2.5/4.0,
2.0/2.4 I4, World Engine, Tigershark MultiAir, 1.3/1.4/2.0 turbo, 2.7/3.5/4.0 V6, 3.3/3.8 V6, Viper V10,
Cummins (12-valve, 24-valve, common-rail, 6.7), EcoDiesel and CRD diesels, and 4xe / Pacifica plug-in hybrids.

> ⚠️ **Read before use.** AllMakesFree is provided **"as is", without warranty, and at your own risk**.
> It's for information only and isn't a substitute for the official service manual or a qualified technician.
> **Never use it while driving.** See [DISCLAIMER.md](DISCLAIMER.md).

> AllMakesFree is an independent project. It is **not affiliated with or endorsed by Stellantis, FCA US, Dodge, Ram,
> Chrysler, Jeep, Mopar, or Cummins**. See [TRADEMARKS.md](TRADEMARKS.md).

---

## Which vehicles can connect?
| Vehicle | What works |
|---|---|
| **2008 and newer** (CAN) | Everything: VIN, codes (including permanent codes), live data, health scan, module info |
| **1996–2007** (most use J1850 VPW) | Codes, live data and health scan. Most don't report their VIN, so you **set the make, year, model and engine** in the Vehicle card |
| **Many 2018 and newer** | Reading works normally. A **Secure Gateway** blocks clearing codes from generic adapters, so the light turns off by itself after a repair, or a shop with an authorized tool can clear it |
| **Plug-in hybrids** (4xe, Pacifica Hybrid, Hornet R/T) | Engine codes and data read normally. Battery and electric-drive data aren't part of generic OBD-II |
| **1996–2002 Ram 2500/3500 over 8,500 lb GVWR** (5.9 HD, 8.0 V10) | Many weren't OBD-II emissions-certified and may not connect. If yours does, everything works |
| **1998.5–2002 24-valve Cummins** | Limited: a few readings and codes. Detailed engine data needs a Chrysler DRB III-type tool |
| **1994–1998 12-valve Cummins** | No engine computer, so there's nothing to read. Use the maintenance and upgrade pages |
| **1994–1995 models** | Most are OBD-I, with no OBD-II port. Use **Look up a code** with the key on-off trick (below) |

Fully electric models aren't covered.

## Download & run
Download **AllMakesFree.exe** from the release and double-click it. You don't need to install or unzip anything.
(The release zip has the same app plus the license and legal documents.)

Each time it opens, the app shows the **liability waiver**. Tick the box and click **I Agree** to continue;
**Decline** closes the app.

> **Windows SmartScreen:** the .exe isn't code-signed, so Windows may say "Windows protected your PC".
> Click **More info → Run anyway**. If you'd rather not, run it from source (below) so you can read every line first.

### Run from source
```
pip install -r requirements.txt
python ram_diag.py
```
To rebuild the exe:
```
pip install pyinstaller
python icon.py AllMakesFree.ico
pyinstaller --onefile --windowed --name AllMakesFree --icon AllMakesFree.ico --add-data "LICENSE;." --add-data "THIRD_PARTY_NOTICES.md;." --add-data "DISCLAIMER.md;." --add-data "PRIVACY.md;." --add-data "TRADEMARKS.md;." ram_diag.py
```
The `--add-data` options put the license and legal documents inside the exe, where **About & licenses** shows them.

## Connect
1. Plug an **ELM327-compatible adapter** (USB, or Bluetooth paired in Windows) into the OBD-II port under the dash.
   For **1996–2007 vehicles** it must support **J1850 VPW**. Most full-featured ELM327 adapters do, but some cheap
   CAN-only clones don't. If your adapter has an HS/MS switch, set it to **HS**.
2. Turn the key to RUN, or start the engine.
3. The app finds the adapter automatically, remembers it, and reconnects if the connection drops.
   It tries CAN first, then J1850, then the adapter's automatic search. J1850 is slower, so expect a few
   updates per second on older vehicles.

Bluetooth LE-only adapters (no COM port) aren't supported.

No vehicle handy? Pick a **demo vehicle** (cars, minivans, SUVs and every Ram generation) on the Dashboard and click **Try demo**.

## Reading codes without an adapter (key on-off trick)
Without starting the engine, turn the key **ON-OFF-ON-OFF-ON** (ending ON) within about 5 seconds.
- **1994–1995:** the check-engine light flashes two-digit codes. For example, 4 flashes, a pause, then 2 flashes = **42**. **55** means the end.
- **Many newer models** show P-codes in the odometer instead.

Type the code into **Look up a code** on the Trouble Codes page.

## Features
| Page | What it does |
|---|---|
| Dashboard | Connection status, vehicle details (read from the VIN, or set by you: make, year, model, engine, transmission), live gauges (boost on turbo engines), fuel trims and trend charts |
| Trouble Codes | Stored, pending and permanent codes from the engine and transmission computers, engine-specific possible causes, service-manual-style steps, freeze frame, clear codes (with confirmation), **Look up a code** (OBD-I flash codes and P-codes), and an Owner's manual search |
| Live Data | Every supported sensor, with min/max, a chart and CSV recording |
| Health Report | A 0–100 score and findings, with suggested checks |
| Maintenance & Upgrades | Owner's-manual-type specs, service schedule (including timing belts), and reliability, towing and comfort suggestions for your model and engine |
| Vehicle Settings | Read-only module and calibration info, plus a checklist of service functions to perform with hand tools, the service manual, or a dealer-level tool |
| Privacy & Data | General information on connected services for your vehicle's year, official ways to manage them, and your data rights |

## What AllMakesFree does **not** do
- It doesn't write, change, or unlock vehicle module settings, calibrations or software. The only thing it can change is the
  standard "clear codes" request, after a confirmation. It never bypasses the Secure Gateway.
- It doesn't provide instructions to disable, bypass, remove or modify emissions equipment, safety systems,
  telematics equipment, or tracking devices.
- It doesn't include engine tunes, performance or emissions-related modifications, or lighting or safety-reminder overrides.
- It doesn't contain manufacturer software, calibration files, security algorithms, or service-manual text. The manual-style steps,
  specs and code descriptions are written independently; always confirm them in the official manual.
- It doesn't collect or send any data. See [PRIVACY.md](PRIVACY.md).

---

## Legal

| Document | What it covers |
|---|---|
| [LICENSE](LICENSE) | **MIT License**: free to use, copy, modify and share. Provided "as is" with no warranty or liability |
| [DISCLAIMER.md](DISCLAIMER.md) | Terms of use, safety, assumption of risk, limitation of liability, indemnification |
| [PRIVACY.md](PRIVACY.md) | No data collection; what's stored locally |
| [TRADEMARKS.md](TRADEMARKS.md) | Trademark notices and non-affiliation |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | Licenses for bundled open-source software (Python, Tcl/Tk, pySerial, PyInstaller) |

The same documents are built into the app: click **About & licenses** at the bottom of the sidebar.

**When you redistribute** the app or source, keep `LICENSE`, `DISCLAIMER.md`, `PRIVACY.md`, `TRADEMARKS.md` and
`THIRD_PARTY_NOTICES.md` with it. Modified versions must not be presented as the original project.

**Summary:**
- **Free, as is, at your own risk.**
- The authors aren't liable for any damage, injury, fines, or other loss from using it.
- You're responsible for following all laws, including emissions and safety laws.
- Not affiliated with any vehicle manufacturer.

Copyright © 2026 The AllMakesFree Author(s). Released under the MIT License.
