"""
Knowledge base for Dodge, Ram, Chrysler and Jeep vehicles from 1994 on: trouble codes with
engine-specific notes, OBD-I flash codes, live-data health rules, maintenance, upgrades, and a
checklist of service and configuration items (done with other tools, not by this app).

"Commonly reported" = owner/technician experience, not factory data. Test before buying parts.
"""
import datetime
import statistics

# Older engines (2nd gen, plus the 5.9 Magnum / V10 carried into early 3rd gen) get the classic
# code text and service steps (distributor ignition, governor-pressure transmissions, etc.).
CLASSIC_FAMILIES = {"magnum", "v10", "cummins12", "cummins24"}

# (description, severity 0-3, generic advice, tags)
DTC_DB = {
    "P0011": ("Intake cam timing over-advanced (bank 1)", 2, "Low or wrong-viscosity oil, sticking VVT oil control solenoid, cam phaser wear. Check oil level and condition first.", ["vvt", "oil"]),
    "P0014": ("Exhaust cam timing over-advanced (bank 1)", 2, "Oil level/viscosity, VVT solenoid, phaser.", ["vvt", "oil"]),
    "P0016": ("Crank/cam correlation (bank 1)", 2, "VVT solenoid, cam phaser, cam/crank sensor, or timing chain stretch.", ["vvt", "oil"]),
    "P0017": ("Crank/cam correlation (bank 1 sensor B)", 2, "See P0016.", ["vvt", "oil"]),
    "P0018": ("Crank/cam correlation (bank 2)", 2, "See P0016.", ["vvt", "oil"]),
    "P0019": ("Crank/cam correlation (bank 2 sensor B)", 2, "See P0016.", ["vvt", "oil"]),
    "P0021": ("Intake cam timing over-advanced (bank 2)", 2, "See P0011.", ["vvt", "oil"]),
    "P0024": ("Exhaust cam timing over-advanced (bank 2)", 2, "See P0011.", ["vvt", "oil"]),
    "P0068": ("MAP / throttle position correlation", 2, "Vacuum leak, dirty throttle body, or MAP sensor.", ["intake"]),
    "P0087": ("Fuel rail pressure too low", 3, "Clogged fuel filter, weak lift/supply pump, or high-pressure pump/regulator. Can stall or limp.", ["fuel"]),
    "P0088": ("Fuel rail pressure too high", 2, "Pressure regulator/control valve or rail pressure sensor.", ["fuel"]),
    "P0101": ("Mass airflow sensor range/performance", 2, "Dirty/failed MAF, air leak after the MAF, or a clogged air filter.", ["intake"]),
    "P0106": ("MAP sensor range/performance", 2, "MAP sensor, vacuum leak, or wiring.", ["intake"]),
    "P0107": ("MAP sensor circuit low", 2, "MAP sensor connector/wiring or failed sensor.", ["intake"]),
    "P0108": ("MAP sensor circuit high", 2, "MAP sensor connector/wiring or failed sensor.", ["intake"]),
    "P0111": ("Intake air temp sensor performance", 1, "IAT sensor or connector.", []),
    "P0112": ("Intake air temp sensor circuit low", 1, "IAT sensor or wiring short.", []),
    "P0113": ("Intake air temp sensor circuit high", 1, "IAT sensor unplugged/open circuit.", []),
    "P0117": ("Coolant temp sensor circuit low", 2, "ECT sensor or wiring.", ["cooling"]),
    "P0118": ("Coolant temp sensor circuit high", 2, "ECT sensor or wiring.", ["cooling"]),
    "P0125": ("Insufficient coolant temp for closed loop", 1, "Thermostat stuck open or ECT sensor.", ["cooling"]),
    "P0128": ("Coolant below thermostat regulating temperature", 1, "Thermostat stuck open (very common). Also check coolant level.", ["cooling"]),
    "P0171": ("System too lean (bank 1)", 2, "Vacuum leak (intake gaskets, PCV hose, brake booster hose, intake tube), weak fuel pump/filter, dirty injectors, or an exhaust leak ahead of the O2 sensor. A smoke test is the fastest check.", ["lean", "intake"]),
    "P0174": ("System too lean (bank 2)", 2, "See P0171. Both banks lean = shared cause (vacuum leak, fuel pressure).", ["lean", "intake"]),
    "P0172": ("System too rich (bank 1)", 2, "Leaking injector, high fuel pressure, bad upstream O2, dirty air filter.", ["rich"]),
    "P0175": ("System too rich (bank 2)", 2, "See P0172.", ["rich"]),
    "P0234": ("Turbo overboost", 2, "Sticking turbo vanes/wastegate or boost sensor.", ["turbo"]),
    "P0299": ("Turbo underboost", 2, "Boost leak (intercooler hoses/clamps), sticking VGT vanes, exhaust leak, or boost sensor.", ["turbo"]),
    "P2262": ("Turbo boost pressure not detected", 2, "Boost sensor/hose or turbo actuator.", ["turbo"]),
    "P2096": ("Post-catalyst fuel trim too lean (bank 1)", 1, "Exhaust leak, O2 sensor, or catalyst aging.", ["lean", "cat"]),
    "P2097": ("Post-catalyst fuel trim too rich (bank 1)", 1, "O2 sensor or catalyst.", ["cat"]),
    "P2098": ("Post-catalyst fuel trim too lean (bank 2)", 1, "Exhaust leak, O2 sensor, or catalyst aging.", ["lean", "cat"]),
    "P2099": ("Post-catalyst fuel trim too rich (bank 2)", 1, "O2 sensor or catalyst.", ["cat"]),
    "P2187": ("System too lean at idle (bank 1)", 2, "Classic vacuum-leak symptom. Smoke-test the intake/PCV.", ["lean", "intake"]),
    "P2189": ("System too lean at idle (bank 2)", 2, "Classic vacuum-leak symptom. Smoke-test the intake/PCV.", ["lean", "intake"]),
    "P0300": ("Random/multiple cylinder misfire", 3, "Worn spark plugs, ignition coils, vacuum leak, low fuel pressure, or a mechanical problem. If the check-engine light FLASHES, ease off: it can destroy the catalytic converters.", ["misfire"]),
    **{f"P030{n}": (f"Cylinder {n} misfire", 3, f"Swap the cylinder {n} coil with a neighbour. If the misfire follows the coil, replace the coil. Otherwise check the spark plug, injector and compression. Odd cylinders are bank 1, even cylinders are bank 2.", ["misfire"]) for n in range(1, 9)},
    **{f"P035{n}": (f"Ignition coil {n} circuit", 2, f"Coil {n} or its connector/wiring.", ["misfire"]) for n in range(1, 9)},
    **{f"P020{n}": (f"Injector circuit, cylinder {n}", 2, f"Injector {n} or its wiring.", ["misfire"]) for n in range(1, 9)},
    "P0335": ("Crankshaft position sensor circuit", 3, "CKP sensor or wiring; may stall or not start.", []),
    "P0340": ("Camshaft position sensor circuit (bank 1)", 2, "CMP sensor or wiring.", ["vvt"]),
    "P0345": ("Camshaft position sensor circuit (bank 2)", 2, "CMP sensor or wiring.", ["vvt"]),
    "P0401": ("EGR flow insufficient", 2, "Carbon in the EGR valve/cooler/passages, or the EGR valve.", ["egr"]),
    "P0404": ("EGR circuit range/performance", 2, "EGR valve sticking or its position sensor.", ["egr"]),
    "P0420": ("Catalyst efficiency below threshold (bank 1)", 1, "Aging catalytic converter, exhaust leak, or a lazy downstream O2 sensor. Fix any misfire or fuel-trim problem first.", ["cat"]),
    "P0430": ("Catalyst efficiency below threshold (bank 2)", 1, "See P0420.", ["cat"]),
    "P0440": ("EVAP system malfunction", 1, "EVAP leak, purge valve, or the leak-detection unit at the canister.", ["evap"]),
    "P0441": ("EVAP incorrect purge flow", 1, "Purge solenoid stuck or cracked purge line.", ["evap"]),
    "P0442": ("EVAP small leak detected", 1, "Gas cap seal, cracked EVAP hose, or the canister leak-detection unit.", ["evap"]),
    "P0455": ("EVAP large leak detected", 1, "Loose/missing gas cap, disconnected EVAP hose, purge valve stuck open.", ["evap"]),
    "P0456": ("EVAP very small leak detected", 1, "Most often the gas cap seal. Then cracked EVAP lines or the leak-detection unit at the charcoal canister (commonly reported on Ram trucks and Jeeps). Not urgent, but it fails emissions tests.", ["evap"]),
    "P0457": ("EVAP leak (fuel cap loose/off)", 1, "Tighten or replace the gas cap.", ["evap"]),
    "P0471": ("Exhaust back-pressure sensor range/performance", 2, "Sensor or its tube clogged with soot (commonly reported on the 6.7 Cummins).", ["diesel", "turbo"]),
    "P0500": ("Vehicle speed sensor", 2, "Wheel speed or output speed sensor; affects shifting and the speedometer.", ["trans"]),
    "P0506": ("Idle RPM lower than expected", 1, "Dirty electronic throttle body; clean it and do an idle relearn.", ["intake"]),
    "P0507": ("Idle RPM higher than expected", 1, "Vacuum leak or dirty throttle body.", ["intake"]),
    "P0520": ("Engine oil pressure sensor/switch circuit", 2, "Sensor/wiring failure is common, but CHECK THE OIL LEVEL FIRST. Confirm with a mechanical gauge if in doubt.", ["oil"]),
    "P0521": ("Engine oil pressure range/performance", 3, "Could be a failed sensor or REAL low oil pressure. Check oil now. Don't drive if the oil light is on or the engine is noisy.", ["oil"]),
    "P0522": ("Engine oil pressure sensor low voltage", 2, "Sensor or wiring; check the oil level to be safe.", ["oil"]),
    "P0523": ("Engine oil pressure sensor high voltage", 2, "Sensor or wiring.", ["oil"]),
    "P0540": ("Intake air heater circuit", 2, "Grid heater relay, its cables or the heater (diesel). Hard cold starts and white smoke.", ["diesel"]),
    "P0562": ("System voltage low", 2, "Weak battery, failing alternator, or loose/corroded cables or grounds.", ["charging"]),
    "P0563": ("System voltage high", 2, "Alternator/voltage regulation fault.", ["charging"]),
    "P0622": ("Generator field control circuit", 2, "Alternator or the PCM-to-alternator wire.", ["charging"]),
    "P0627": ("Fuel pump control circuit open", 3, "Fuel pump relay/module, wiring, or the pump. May stall or not start.", ["fuel"]),
    "P0480": ("Cooling fan control circuit", 2, "Electric fan relay/module or wiring. Watch temps when towing.", ["cooling"]),
    "P2181": ("Cooling system performance", 2, "Thermostat, low coolant, or fan problem.", ["cooling"]),
    "P2135": ("Throttle position sensor A/B correlation", 3, "Electronic throttle body; often limp mode. Check the connector.", ["intake"]),
    "P2111": ("Throttle actuator stuck open", 3, "Electronic throttle body.", ["intake"]),
    "P2112": ("Throttle actuator stuck closed", 3, "Electronic throttle body.", ["intake"]),
    "P2299": ("Brake/accelerator pedal conflict", 1, "Both pedals pressed at once, or a faulty brake switch.", []),
    "P1521": ("Incorrect engine oil type detected", 2, "The engine computer thinks the oil is the wrong viscosity, usually from the oil pressure response of the VVT/MDS system. Change to the exact oil grade on the fill cap.", ["oil"]),
    "P3400": ("Cylinder deactivation (MDS) system, bank 1", 2, "MDS solenoid, oil level/type, or a lifter problem.", ["oil", "misfire"]),
    "P3401": ("Cylinder 1 deactivation/MDS solenoid circuit", 2, "MDS solenoid or wiring.", ["oil"]),
    "P0700": ("Transmission control module requested MIL", 2, "The transmission computer has its own code; read the transmission codes. Check the fluid level the proper way and ask a dealer about TCM software updates.", ["trans"]),
    "P0715": ("Transmission input speed sensor", 2, "Input speed sensor or wiring.", ["trans"]),
    "P0720": ("Transmission output speed sensor", 2, "Output speed sensor or wiring.", ["trans"]),
    "P0730": ("Incorrect gear ratio", 2, "Low/old fluid, clutch wear, or adaptation. Check the fluid first.", ["trans"]),
    "P0740": ("Torque converter clutch circuit", 2, "TCC solenoid, wiring or fluid condition.", ["trans"]),
    "P0750": ("Shift solenoid A", 2, "Solenoid pack/valve body or wiring (RFE transmissions).", ["trans"]),
    "P0868": ("Transmission fluid pressure low", 3, "Low fluid or a leak. Check before driving far.", ["trans"]),
    "P0882": ("TCM power input low", 2, "Weak battery or poor power/ground to the TCM.", ["charging", "trans"]),
    "P0218": ("Transmission fluid over-temperature", 2, "Heavy towing, low fluid, cooler blocked. Use tow/haul mode and a lower gear.", ["trans"]),
    "P2002": ("Diesel particulate filter efficiency", 2, "DPF damage, DPF pressure sensor or its hoses.", ["diesel"]),
    "P2459": ("DPF regeneration frequency too high", 2, "Short trips, injector/EGR problem making excess soot, or DPF pressure sensor.", ["diesel"]),
    "P2463": ("DPF soot accumulation", 2, "Too many short trips. A 20-30 min highway drive may let it regenerate; otherwise a forced regen with a scan tool.", ["diesel"]),
    "P20EE": ("SCR NOx catalyst efficiency", 2, "Bad/contaminated DEF, NOx sensor, DEF doser. Commonly reported on both Ram diesels.", ["diesel"]),
    "P20B9": ("DEF heater control circuit", 2, "DEF tank heater/module.", ["diesel"]),
    "P2BAD": ("NOx exceedance - root cause unknown", 2, "Often NOx sensors or DEF quality.", ["diesel"]),
    "U0100": ("Lost communication with engine computer", 3, "Check PCM power/ground, CAN wiring and battery.", ["charging"]),
    "U0101": ("Lost communication with transmission computer", 2, "TCM power/ground or CAN wiring.", ["trans"]),
    "U0121": ("Lost communication with ABS module", 2, "ABS module power/ground or CAN wiring.", []),
    "U0140": ("Lost communication with body computer", 2, "BCM power, CAN wiring, battery.", []),
    "U0155": ("Lost communication with instrument cluster", 1, "Cluster connector or CAN wiring.", []),
    "U0184": ("Lost communication with radio", 1, "Uconnect head unit or CAN wiring.", []),
    "U0198": ("Lost communication with telematics module", 0, "Check the telematics module's fuse, connector and wiring.", []),
}

# Code text for older engines; codes not listed here fall back to DTC_DB and vice versa.
CLASSIC_DTC = {
    "P0106": ("MAP sensor range/performance", 2, "MAP sensor, its vacuum hose, a vacuum leak, or wiring.", ["intake"]),
    "P0107": ("MAP sensor circuit low", 2, "MAP sensor connector/wiring or failed sensor.", ["intake"]),
    "P0108": ("MAP sensor circuit high", 2, "MAP sensor connector/wiring or failed sensor.", ["intake"]),
    "P0111": ("Intake air temp sensor performance", 1, "IAT sensor or connector.", []),
    "P0112": ("Intake air temp sensor circuit low", 1, "IAT sensor or wiring short.", []),
    "P0113": ("Intake air temp sensor circuit high", 1, "IAT sensor unplugged/open circuit.", []),
    "P0117": ("Coolant temp sensor circuit low", 2, "ECT sensor or wiring.", ["cooling"]),
    "P0118": ("Coolant temp sensor circuit high", 2, "ECT sensor or wiring.", ["cooling"]),
    "P0121": ("Throttle position sensor performance", 2, "Worn TPS (common on high-mileage vehicles), connector, or idle stop adjustment.", ["intake"]),
    "P0122": ("Throttle position sensor circuit low", 2, "TPS, its connector, or wiring.", ["intake"]),
    "P0123": ("Throttle position sensor circuit high", 2, "TPS, its connector, or wiring.", ["intake"]),
    "P0125": ("Insufficient coolant temp for closed loop", 1, "Thermostat stuck open or ECT sensor.", ["cooling"]),
    "P0128": ("Coolant below thermostat regulating temperature", 1, "Thermostat stuck open (very common). Also check coolant level.", ["cooling"]),
    "P1281": ("Engine is cold too long", 1, "Thermostat stuck open, or the coolant sensor reading low.", ["cooling"]),
    "P0171": ("System too lean (bank 1)", 2, "Vacuum leak (intake gaskets, PCV, brake booster hose), weak fuel pump or clogged filter, dirty injectors, or an exhaust leak ahead of the O2 sensor. A smoke test is the fastest check.", ["lean", "intake"]),
    "P0174": ("System too lean (bank 2)", 2, "See P0171. Both banks lean = shared cause (vacuum leak, fuel pressure).", ["lean", "intake"]),
    "P0172": ("System too rich (bank 1)", 2, "Leaking injector, high fuel pressure, bad upstream O2, dirty air filter.", ["rich"]),
    "P0175": ("System too rich (bank 2)", 2, "See P0172.", ["rich"]),
    "P0300": ("Random/multiple cylinder misfire", 3, "Spark plugs, plug wires, distributor cap and rotor (or coil packs on the V10), vacuum leak, low fuel pressure, or a mechanical problem. If the check-engine light FLASHES, ease off: it can destroy the catalytic converter.", ["misfire"]),
    **{f"P030{n}": (f"Cylinder {n} misfire", 3, f"Check cylinder {n}'s plug wire and spark plug first, then the injector and compression. Odd cylinders are bank 1, even cylinders are bank 2.", ["misfire"]) for n in range(1, 9)},
    **{f"P020{n}": (f"Injector circuit, cylinder {n}", 2, f"Injector {n} or its wiring.", ["misfire"]) for n in range(1, 9)},
    "P0320": ("Crankshaft position / ignition input", 3, "Crank sensor, its wiring, or the distributor pickup. May stall or not start.", []),
    "P0335": ("Crankshaft position sensor circuit", 3, "CKP sensor or wiring; may stall or not start.", []),
    "P0340": ("Camshaft position sensor circuit", 2, "Cam sensor (in the distributor on Magnum engines) or wiring.", []),
    "P1391": ("Intermittent loss of cam or crank position signal", 2, "Cam or crank sensor, the distributor pickup, or a loose connector. Can cause stalling.", []),
    "P1398": ("Misfire adaptive numerator at limit", 1, "The crank sensor 'relearn' isn't complete, or crank signal variation. Often follows a sensor change.", ["misfire"]),
    "P0420": ("Catalyst efficiency below threshold (bank 1)", 1, "Aging catalytic converter, exhaust leak, or a lazy downstream O2 sensor. Fix any misfire or fuel-trim problem first.", ["cat"]),
    "P0430": ("Catalyst efficiency below threshold (bank 2)", 1, "See P0420.", ["cat"]),
    "P0441": ("EVAP incorrect purge flow", 1, "Purge solenoid stuck, cracked purge line, or a vacuum hose off.", ["evap"]),
    "P0442": ("EVAP small leak detected", 1, "Gas cap seal, cracked EVAP hose, or the leak detection pump.", ["evap"]),
    "P0455": ("EVAP large leak detected", 1, "Loose/missing gas cap, disconnected EVAP hose, purge valve stuck open.", ["evap"]),
    "P0456": ("EVAP very small leak detected", 1, "Most often the gas cap seal, then cracked EVAP lines.", ["evap"]),
    "P1494": ("Leak detection pump switch or mechanical fault", 1, "The leak detection pump near the charcoal canister, or its vacuum hose.", ["evap"]),
    "P1495": ("Leak detection pump solenoid circuit", 1, "Leak detection pump or wiring.", ["evap"]),
    "P0500": ("Vehicle speed sensor", 2, "Speed sensor on the transmission/transfer case, or wiring. Affects the speedometer and shifting.", ["trans"]),
    "P0505": ("Idle air control system", 1, "Dirty or failing idle air control motor, dirty throttle body, or a vacuum leak.", ["intake"]),
    "P1294": ("Target idle not reached", 1, "Vacuum leak, dirty throttle body, or the idle air control motor.", ["intake"]),
    "P0522": ("Engine oil pressure sensor low voltage", 2, "Sensor or wiring; check the oil level to be safe.", ["oil"]),
    "P0523": ("Engine oil pressure sensor high voltage", 2, "Sensor or wiring.", ["oil"]),
    "P0551": ("Power steering pressure switch", 1, "Switch or wiring.", []),
    "P0600": ("Engine computer internal communication", 2, "Engine computer or its power and grounds.", []),
    "P1682": ("Charging system voltage too low", 2, "Alternator, belt, battery cables or grounds.", ["charging"]),
    "P1492": ("Battery temperature sensor high", 1, "Sensor (on many vehicles it's in the engine computer) or wiring.", ["charging"]),
    "P1493": ("Battery temperature sensor low", 1, "Sensor or wiring.", ["charging"]),
    "P0622": ("Generator (alternator) field not switching", 2, "Alternator, its field wire, or the engine computer driver.", ["charging"]),
    "P1491": ("Radiator fan relay circuit", 1, "Relay or wiring (if equipped with an electric fan).", ["cooling"]),
    "P1496": ("5-volt sensor supply low", 2, "A shorted sensor or harness pulling down the 5 V supply.", []),
    "P0700": ("Transmission fault requested check-engine light", 2, "Read the transmission codes. Check fluid level and condition first.", ["trans"]),
    "P0711": ("Transmission fluid temperature sensor performance", 1, "Sensor or wiring.", ["trans"]),
    "P0712": ("Transmission fluid temperature sensor low", 1, "Sensor or wiring.", ["trans"]),
    "P0713": ("Transmission fluid temperature sensor high", 1, "Sensor or wiring.", ["trans"]),
    "P0720": ("Transmission output speed sensor", 2, "Output speed sensor or wiring.", ["trans"]),
    "P0740": ("Torque converter clutch system", 2, "TCC solenoid, wiring or fluid condition.", ["trans"]),
    "P0743": ("Torque converter clutch solenoid circuit", 2, "Solenoid or wiring.", ["trans"]),
    "P0748": ("Governor pressure solenoid circuit", 2, "Governor pressure solenoid or wiring (46RE/47RE).", ["trans"]),
    "P1740": ("Torque converter clutch or overdrive solenoid performance", 2, "Solenoid pack or fluid condition.", ["trans"]),
    "P1756": ("Governor pressure not equal to target", 2, "Governor pressure sensor or solenoid, a dirty filter or low fluid (46RE/47RE). Symptoms: slipping or no upshift.", ["trans"]),
    "P1762": ("Governor pressure sensor offset", 1, "Governor pressure sensor or wiring.", ["trans"]),
    "P1763": ("Governor pressure sensor voltage high", 1, "Governor pressure sensor or wiring.", ["trans"]),
    "P1764": ("Governor pressure sensor voltage low", 1, "Governor pressure sensor or wiring.", ["trans"]),
    "P0216": ("Injection timing control circuit (24-valve)", 2, "Commonly linked to the VP44 injection pump, its wiring, or low fuel supply pressure. Check lift pump pressure first.", ["diesel", "fuel"]),
    "P0251": ("Injection pump fuel metering (24-valve)", 2, "VP44 injection pump or low fuel supply pressure.", ["diesel", "fuel"]),
    "P1688": ("Injection pump internal fault (24-valve)", 3, "VP44 injection pump controller. Check supply pressure, grounds and battery voltage before replacing the pump.", ["diesel", "fuel"]),
    "P1689": ("No communication between engine computer and injection pump (24-valve)", 3, "Wiring, grounds or the VP44 pump. Can cause no-start or stalling.", ["diesel", "fuel"]),
    "P1693": ("Code set in the companion engine module (24-valve)", 2, "The Cummins engine module has its own code. A DRB III-type tool can read it. Often appears with VP44 codes.", ["diesel"]),
    "P0380": ("Intake air heater circuit (24-valve)", 2, "Grid heater relays, their cables, or the heater. Hard cold starts and white smoke.", ["diesel"]),
}

# Chrysler OBD-I two-digit flash codes (1994-1995). Read with the key ON-OFF-ON-OFF-ON trick.
OBD1_CODES = {
    "11": ("No crank reference signal / timing", "Crank or distributor pickup signal not seen during cranking; also sets if the battery was disconnected recently."),
    "12": ("Battery was disconnected recently", "Normal after a battery disconnect. Ignore unless it keeps returning."),
    "13": ("MAP sensor vacuum not changing", "Cracked or disconnected MAP vacuum hose, or the sensor."),
    "14": ("MAP sensor voltage out of range", "MAP sensor or its wiring."),
    "15": ("No vehicle speed signal", "Vehicle speed sensor or wiring."),
    "17": ("Engine cold too long", "Thermostat stuck open."),
    "21": ("Oxygen sensor signal stays at center", "O2 sensor or its heater circuit."),
    "22": ("Coolant temperature sensor out of range", "Sensor or wiring."),
    "23": ("Intake air temperature sensor out of range", "Sensor or wiring."),
    "24": ("Throttle position sensor out of range", "TPS or wiring."),
    "25": ("Idle air control motor circuit", "Idle air control motor or wiring."),
    "27": ("Fuel injector control circuit", "Injector or injector driver wiring."),
    "31": ("EVAP purge solenoid circuit", "Purge solenoid or wiring."),
    "32": ("EGR system fault", "EGR valve, solenoid or vacuum hose (if equipped)."),
    "33": ("A/C clutch relay circuit", "Relay or wiring."),
    "34": ("Speed control solenoid circuit", "Cruise control servo or wiring."),
    "35": ("Radiator fan relay circuit", "Relay or wiring (if equipped)."),
    "37": ("Torque converter clutch / part-throttle unlock solenoid circuit", "Transmission solenoid or wiring."),
    "41": ("Alternator field not switching", "Alternator, field wire or engine computer."),
    "42": ("Auto shutdown (ASD) relay / fuel pump relay circuit", "Relay or wiring. Can cause no-start."),
    "43": ("Ignition coil circuit / misfire", "Coil, distributor or wiring."),
    "44": ("Battery temperature sensor", "Sensor or engine computer."),
    "45": ("Overdrive solenoid circuit", "Overdrive solenoid or wiring."),
    "46": ("Charging voltage too high", "Alternator/voltage regulation."),
    "47": ("Charging voltage too low", "Alternator, belt, battery or cables."),
    "51": ("Running lean", "Vacuum leak, low fuel pressure, or O2 sensor."),
    "52": ("Running rich", "Leaking injector, high fuel pressure, or O2 sensor."),
    "53": ("Engine computer internal fault", "Engine computer; check power and grounds first."),
    "54": ("No camshaft (sync) signal", "Distributor pickup / cam sensor or wiring."),
    "55": ("End of codes", "All stored codes have been shown."),
    "62": ("Engine computer mileage counter error", "Engine computer memory."),
    "63": ("Engine computer can't write to memory", "Engine computer."),
}

# Extra notes per engine family: family -> {code or '*misfire'/'*vvt' group: note}
ENGINE_NOTES = {
    "pentastar": {
        "*misfire": "3.6L Pentastar: a misfire with a ticking noise is commonly reported as a failed rocker arm/lifter (especially 2014-2016). Rear coils and plugs sit under the upper intake plenum. Plugs are due about every 100k mi.",
        "*vvt": "3.6L Pentastar: very sensitive to oil level and grade. Use the grade on the fill cap. Cam phasers and VVT solenoids are common on high-mileage engines.",
        "*oil": "3.6L Pentastar: the oil pressure sensor screws into the plastic oil filter housing, which commonly cracks and leaks. Replace both together.",
        "*cooling": "3.6L Pentastar: the thermostat is replaced as a housing assembly.",
    },
    "hemi": {
        "*misfire": "HEMI: a misfire plus a tick at idle is commonly reported as a collapsed or seized lifter (often wiping a cam lobe). A tick only on cold starts that fades as it warms is more often a broken exhaust manifold bolt (very common, no misfire). 2009+ Eagle HEMIs have 16 plugs (2 per cylinder).",
        "*oil": "HEMI: the oil pressure also controls MDS (cylinder deactivation) and VVT. Wrong oil grade sets P1521 and MDS faults. Use the grade on the fill cap.",
        "*vvt": "HEMI: VVT cam phaser and its solenoid are behind the timing cover. Check oil level and grade first.",
    },
    "powertech": {
        "*misfire": "3.7/4.7 PowerTech: check coils and plugs first. On the 4.7, a dead misfire after any overheating is commonly reported as a dropped valve seat, so do a compression test before buying parts.",
        "*vvt": "3.7/4.7 PowerTech: cam/crank correlation codes on high-mileage engines often mean timing chain, guide or tensioner wear.",
        "*cooling": "3.7/4.7: these engines don't tolerate overheating. Fix cooling issues right away.",
    },
    "ecodiesel": {
        "*egr": "3.0 EcoDiesel: the EGR cooler has had recalls. Ask a dealer to check your VIN.",
        "*diesel": "3.0 EcoDiesel: soot load, DEF quality and regen status need AlfaOBD/JScan/wiTECH. Generic OBD-II can't read them.",
        "*oil": "3.0 EcoDiesel: use only the diesel oil spec in the owner's manual.",
    },
    "cummins": {
        "*turbo": "6.7 Cummins: the variable-geometry turbo vanes commonly stick from soot (underboost or no exhaust-brake). Cleaning, or an actuator relearn with a scan tool, often fixes it.",
        "*diesel": "6.7 Cummins: DPF soot load, regen status and DEF data need AlfaOBD/JScan. Lots of idling and short trips cause soot codes. Never remove emissions parts: it's illegal and voids warranty and resale.",
        "*fuel": "6.7 Cummins: change both fuel filters (engine and frame-mounted water separator) on schedule. Low rail pressure often starts there.",
        "*egr": "6.7 Cummins: EGR valve and cooler carbon up with idling. EGR cooler leaks show as coolant loss with no visible leak.",
    },
    "magnum": {
        "*misfire": "Magnum V6/V8: distributor ignition. Check the cap, rotor and plug wires first; cracked caps and worn rotors are very common at this age. Also check for a vacuum leak.",
        "*lean": "Magnum 5.2/5.9: a leaking intake-manifold 'belly pan' (plenum) gasket is commonly reported. It can cause vacuum leaks, high oil consumption and lean codes.",
        "*intake": "Magnum: the idle air control motor and throttle body get dirty with age. Clean them and check the vacuum hoses.",
        "*oil": "Magnum: the oil pressure sending unit near the distributor is a common oil leak.",
        "*cooling": "Magnum: check the thermostat, water pump and mechanical fan clutch. A weak fan clutch causes overheating at idle and when towing.",
    },
    "v10": {
        "*misfire": "8.0 V10: check the coil packs, plug wires and spark plugs. Leaking or broken exhaust manifold studs are commonly reported and can make a ticking noise.",
        "*cooling": "8.0 V10: runs warm under load. Keep the cooling system and fan clutch in top shape, especially when towing.",
        "*lean": "8.0 V10: check for intake and exhaust leaks ahead of the O2 sensors.",
    },
    "cummins24": {
        "*fuel": "24-valve Cummins: the VP44 injection pump depends on good fuel supply pressure. A weak lift pump is commonly reported as the cause of VP44 problems, so check supply pressure with a gauge before replacing the pump.",
        "*diesel": "24-valve Cummins: detailed engine codes and data live in the Cummins engine module. Generic OBD-II only sees part of it; a DRB III-type tool reads the rest.",
        "*cooling": "Some 1998-1999 Cummins blocks are commonly reported to crack on the side ('53' block). Check for external coolant leaks on the driver's side of the block.",
    },
    "cummins12": {
        "*diesel": "12-valve Cummins: fully mechanical, so there are no engine codes. Monitor it with boost, EGT (pyrometer) and fuel pressure gauges.",
    },
    "cummins_cr": {
        "*fuel": "5.9 common-rail Cummins: keep the fuel filter fresh and drain the water separator. Water and dirt damage the injectors. Low rail pressure often starts with a clogged filter or a weak lift pump.",
        "*diesel": "5.9 common-rail Cummins (2003-2007): no DPF or DEF. Injector balance and detailed fuel data need a pro scan tool.",
        "*turbo": "5.9 common-rail Cummins: check the intercooler boots and clamps for boost leaks.",
    },
    "hurricane": {
        "*turbo": "3.0 Hurricane: twin-turbo. Boost leaks at the couplers and clamps after the turbos cause underboost codes.",
        "*misfire": "3.0 Hurricane: check the coils and plugs first. Use only the plug type in the owner's manual.",
        "*oil": "3.0 Hurricane: use the exact oil grade on the fill cap. Turbocharged engines are hard on dirty oil.",
    },
}

ENGINE_NOTES.update({
    "amc": {
        "*misfire": "2.5/4.0 AMC engine: 1994-1999 engines use a distributor (check the cap, rotor and plug wires); 2000 and later 4.0s use a coil rail. A cracked exhaust manifold (common on 1999-2004 4.0s) can also cause a tick and lean codes.",
        "*lean": "4.0 I6: a cracked exhaust manifold ahead of the upstream O2 sensor is commonly reported and pulls in air, causing lean codes. Check for vacuum leaks too.",
        "*oil": "4.0 I6: oil leaks from the oil filter adapter, rear main seal and valve cover are very common. A worn oil pressure sender gives false low readings.",
        "*cooling": "4.0 I6: keep the radiator, fan clutch and thermostat healthy. A tired cooling system overheats off-road and when towing.",
        "*intake": "AMC engine: clean the throttle body and idle air control motor, and check the vacuum hoses.",
    },
    "chrysler4": {
        "*misfire": "2.0/2.4 I4: check the coil pack, plug wires and plugs first. A misfire with coolant loss on the 2.0 (Neon) is commonly reported as a head gasket leak.",
        "*cooling": "2.0/2.4 I4: head gasket leaks are commonly reported, especially after overheating. Check for coolant loss and bubbles in the coolant reservoir.",
        "*oil": "2.0/2.4 I4: valve cover and cam seal oil leaks are common. These engines have a timing belt: check when it was last replaced.",
        "*turbo": "2.4 turbo (SRT-4 / PT Cruiser GT): check boost hoses, the intercooler couplers and the wastegate.",
    },
    "mitsu_v6": {
        "*misfire": "Mitsubishi 2.5/3.0 V6: check the plug wires and the rear-bank plugs (hard to reach). Blue smoke at startup is commonly reported as worn valve guide seals.",
        "*oil": "Mitsubishi V6: the timing belt also drives the water pump. A due belt is a major risk on this interference-type engine.",
    },
    "ohv_v6": {
        "*misfire": "3.3/3.8 V6: check the coil pack, plug wires and plugs first; then for vacuum leaks.",
        "*oil": "3.3/3.8 V6: the oil pressure sending unit and the valve covers are common leak points. The 3.8 in the 2007-2011 Wrangler is commonly reported to burn oil, so check the level between changes.",
        "*cooling": "3.3/3.8 V6: check the water pump, thermostat and radiator fans.",
    },
    "lh_v6": {
        "*oil": "2.7 V6: commonly reported to sludge. Change the oil often with the correct grade. Its water pump is inside the engine, driven by the timing chain: unexplained coolant loss can mean coolant is getting into the oil, so check it right away.",
        "*cooling": "2.7 V6: the internal water pump can leak coolant into the oil, which ruins the engine. Coolant loss with no visible leak is urgent. The 3.2/3.5 SOHC has a timing belt that also drives its water pump.",
        "*misfire": "2.7/3.5/4.0 V6: check the coils and plugs first (rear plugs sit under the intake plenum on some models).",
        "*intake": "2.7/3.5 V6: check the PCV valve and hoses and the intake plenum for vacuum leaks.",
    },
    "world": {
        "*misfire": "1.8/2.0/2.4 World Engine: check the coil-on-plug coils and plugs first.",
        "*vvt": "World Engine: dual variable valve timing is sensitive to oil level and grade. Use the grade on the fill cap.",
        "*oil": "World Engine: oil consumption is reported on some high-mileage engines. Check the level between changes.",
    },
    "tigershark": {
        "*misfire": "Tigershark MultiAir: a misfire on one cylinder with rough running is commonly reported as a failing MultiAir valve actuator ('brick'). Check coils and plugs first.",
        "*oil": "Tigershark 2.4: oil consumption is commonly reported. Check the level between changes and keep it full; low oil also upsets the MultiAir actuator.",
        "*vvt": "MultiAir uses engine oil to work the intake valves. Use the exact oil grade on the fill cap and change it on time.",
    },
    "multiair": {
        "*misfire": "1.4 MultiAir turbo: check the coils and plugs first, then the MultiAir valve actuator ('brick').",
        "*turbo": "1.4 turbo: boost leaks at the intercooler hoses and a sticking wastegate cause underboost codes.",
        "*oil": "1.4 MultiAir: use the exact oil spec on the fill cap; the MultiAir system depends on clean oil.",
    },
    "gme": {
        "*turbo": "2.0/1.3 turbo: boost leaks at the charge-air hoses and couplers cause underboost codes. Check them before replacing sensors.",
        "*misfire": "2.0/1.3 turbo: check the coils and plugs first. Use only the oil spec in your manual: these engines are sensitive to oil quality.",
        "*charging": "Many 2.0 turbo Jeeps have an eTorque (belt starter-generator) or 4xe plug-in hybrid system with an extra battery. Charging codes may involve those parts, so check your manual.",
    },
    "viper": {
        "*cooling": "Viper V10: runs hot in traffic. Keep the radiator, fans and coolant in top shape.",
        "*misfire": "Viper V10: check the coil packs, plug wires and plugs first.",
    },
    "crd": {
        "*diesel": "CRD diesel: EGR, glow plug and injector problems are commonly reported. Detailed engine data needs a pro scan tool.",
        "*fuel": "CRD diesel: change the fuel filter on schedule and drain water. Low rail pressure often starts with a clogged filter.",
        "*turbo": "CRD diesel: check the intercooler hoses for boost leaks and the turbo vanes for sticking.",
    },
    "fiat_diesel": {
        "*diesel": "ProMaster 3.0 diesel: DPF and EGR data need AlfaOBD or wiTECH. Short trips cause soot codes.",
        "*fuel": "ProMaster 3.0 diesel: change the fuel filter on schedule and drain the water separator.",
    },
})

ALL_ENGINES_NOTE = {
    "cummins24": "Cummins 5.9: inspect the 'KDP' (a timing-cover dowel pin that can work loose). Securing it is a common preventive fix.",
    "cummins12": "Cummins 5.9: inspect the 'KDP' (a timing-cover dowel pin that can work loose). Securing it is a common preventive fix.",
}

# Service-manual-style diagnostic steps by system (written for this app; confirm specs in the
# factory service manual for your exact vehicle).
MANUAL_STEPS = {
    "misfire": [
        "Confirm which cylinder(s): check the freeze frame and watch for the code returning.",
        "Remove and inspect the spark plug(s): wear, oil fouling, cracked insulator. Check the gap against the manual spec.",
        "Swap the ignition coil with a neighbouring cylinder. If the misfire moves, replace the coil.",
        "Check the injector: connector, resistance against the manual spec, and the noid-light pulse.",
        "Run a compression or leak-down test. Low on one cylinder = valve, lifter/rocker or ring problem.",
        "Rule out vacuum leaks near that cylinder (intake gasket).",
    ],
    "lean": [
        "Compare fuel trims at idle and at a steady 2,500 rpm: lean only at idle = vacuum leak; lean under load = fuel supply.",
        "Smoke-test the intake, PCV and brake booster hoses.",
        "Test fuel pressure with a gauge against the manual spec (key-on and running).",
        "Check the MAP (or MAF) sensor reading against barometric pressure with the key on and the engine off.",
        "Look for exhaust leaks ahead of the upstream O2 sensors.",
    ],
    "rich": [
        "Check the air filter and intake for restrictions.",
        "Test fuel pressure and look for a leaking injector (pressure drop after shutdown).",
        "Check upstream O2/air-fuel sensor response and the coolant temp sensor reading against actual temperature.",
    ],
    "evap": [
        "Inspect the gas cap seal and filler neck; replace the cap if the seal is cracked.",
        "Smoke-test the EVAP system through the service port.",
        "Command the purge valve and the leak-detection unit (ESIM/NVLD) with a scan tool and verify they work.",
        "Inspect EVAP lines along the frame and at the charcoal canister.",
    ],
    "cooling": [
        "Check coolant level and condition COLD. Use only the coolant type in the manual (OAT).",
        "Watch coolant temp warm up. It should level off near the thermostat's rated temperature.",
        "Check fan operation (command it with a scan tool) and radiator airflow.",
        "Pressure-test the cooling system and cap; look for external leaks and coolant in the oil.",
    ],
    "charging": [
        "Battery: about 12.6 V engine off, then a load or conductance test.",
        "Charging: 13.5-14.7 V running with loads on.",
        "Voltage-drop test the battery cables and grounds (less than 0.2 V per cable under load).",
        "Check the alternator connector and the generator field circuit from the PCM.",
    ],
    "oil": [
        "Check oil level and grade against the fill cap / manual.",
        "Verify actual oil pressure with a mechanical gauge against the manual spec.",
        "Inspect the oil pressure sensor connector and wiring; replace the sensor if the readings disagree.",
    ],
    "vvt": [
        "Check oil level, grade and condition. VVT depends on clean oil at the right pressure.",
        "Command the VVT/oil-control solenoids with a scan tool and check their resistance against spec.",
        "Check cam and crank sensor signals and connectors.",
        "If the codes persist, check timing chain stretch and cam phasers per the manual procedure.",
    ],
    "trans": [
        "Read transmission (TCM) codes separately.",
        "Check fluid level at the specified temperature (8-speed: fill-plug method with a scan tool reading fluid temp; RFE: dipstick at operating temp).",
        "Use only the fluid in the manual (8-speed: ZF 8&9 speed ATF; RFE: ATF+4).",
        "Ask the dealer about TCM software updates. Do a quick-learn / adaptation reset after repairs.",
    ],
    "intake": [
        "Clean the electronic throttle body (key off), then do the idle/throttle relearn.",
        "Check throttle body and pedal connectors.",
        "Smoke-test for air leaks after the throttle.",
    ],
    "cat": [
        "Fix any misfire or fuel-trim problem first.",
        "Check for exhaust leaks before and between the O2 sensors.",
        "Compare upstream and downstream O2 activity: a downstream sensor copying the upstream one = worn catalyst.",
    ],
    "o2": [
        "Check the O2 heater fuse and connector.",
        "Measure heater resistance against spec and watch sensor switching in live data.",
    ],
    "diesel": [
        "Read DPF soot load, regen status and DEF data with AlfaOBD/JScan/wiTECH.",
        "Inspect the DPF differential-pressure sensor hoses for cracks or soot plugging.",
        "Check DEF quality (refractometer) and the NOx sensor readings.",
        "If soot is high and conditions are met, run a forced regeneration with the scan tool.",
    ],
    "turbo": [
        "Boost-leak test the intercooler, pipes and clamps.",
        "Sweep the VGT actuator with a scan tool and watch the vanes move freely.",
        "Check the boost and exhaust-pressure sensors and their tubes.",
    ],
    "egr": [
        "Command the EGR valve and verify position feedback.",
        "Inspect the EGR valve and passages for carbon.",
        "Watch for unexplained coolant loss (EGR cooler leak).",
    ],
    "fuel": [
        "Replace the fuel filters if they're due.",
        "Check lift/supply pump pressure and volume against the manual spec.",
        "Compare desired vs actual rail pressure in live data.",
    ],
}

# Service-manual-style steps for older engines (2nd gen and early 3rd gen carry-overs).
MANUAL_STEPS_CLASSIC = {
    "misfire": [
        "Confirm which cylinder(s): check the freeze frame and watch for the code returning.",
        "Inspect the distributor cap and rotor (Magnum) or coil packs (V10) for cracks, carbon tracking and corrosion.",
        "Check the plug wire for that cylinder: resistance against the manual spec, and no arcing in the dark.",
        "Remove and inspect the spark plug: wear, oil fouling, cracked insulator. Check the gap against the manual spec.",
        "Check the injector: connector, resistance against the manual spec, and the noid-light pulse.",
        "Run a compression or leak-down test. Low on one cylinder = valve, cam or ring problem.",
        "Rule out vacuum leaks near that cylinder (intake gaskets, plenum gasket).",
    ],
    "lean": [
        "Compare fuel trims at idle and at a steady 2,500 rpm: lean only at idle = vacuum leak; lean under load = fuel supply.",
        "Smoke-test the intake, PCV and brake booster hoses.",
        "Test fuel pressure with a gauge against the manual spec (key-on and running).",
        "Check the MAP sensor reading against barometric pressure with the key on and the engine off.",
        "Look for exhaust leaks ahead of the upstream O2 sensors.",
    ],
    "rich": [
        "Check the air filter and intake for restrictions.",
        "Test fuel pressure and look for a leaking injector (pressure drop after shutdown).",
        "Check upstream O2 sensor response and the coolant temp sensor reading against actual temperature.",
    ],
    "evap": [
        "Inspect the gas cap seal and filler neck; replace the cap if the seal is cracked.",
        "Inspect the EVAP hoses and the leak detection pump near the charcoal canister, including its vacuum line.",
        "Smoke-test the EVAP system.",
        "Check the purge solenoid operation per the manual.",
    ],
    "cooling": [
        "Check coolant level and condition COLD. Use the coolant type in your manual and don't mix types.",
        "Watch coolant temp warm up. It should level off near the thermostat's rated temperature.",
        "Check the mechanical fan clutch (it should resist turning when hot) and radiator airflow.",
        "Pressure-test the cooling system and cap; look for external leaks and coolant in the oil.",
    ],
    "charging": [
        "Battery: about 12.6 V engine off, then a load or conductance test.",
        "Charging: 13.5-14.7 V running with loads on.",
        "Voltage-drop test the battery cables and grounds (less than 0.2 V per cable under load).",
        "Check the alternator connector and the field circuit from the engine computer.",
    ],
    "oil": [
        "Check oil level and grade against your manual.",
        "Verify actual oil pressure with a mechanical gauge against the manual spec.",
        "Inspect the oil pressure sending unit and its connector; replace it if the readings disagree or it leaks.",
    ],
    "trans": [
        "Check fluid level and condition HOT on the dipstick, in neutral or park per the manual.",
        "Use ATF+4 (it replaces ATF+3 in these transmissions).",
        "Change the filter and adjust the front and rear bands per the manual.",
        "Check the governor pressure sensor and solenoid, and the TPS signal. A bad TPS causes erratic shifting.",
    ],
    "intake": [
        "Clean the throttle body and idle air control passage (key off), then follow the manual's idle relearn.",
        "Check the TPS voltage against the manual spec.",
        "Smoke-test for air leaks after the throttle.",
    ],
    "cat": [
        "Fix any misfire or fuel-trim problem first.",
        "Check for exhaust leaks before and between the O2 sensors.",
        "Compare upstream and downstream O2 activity: a downstream sensor copying the upstream one = worn catalyst.",
    ],
    "o2": [
        "Check the O2 heater fuse and connector.",
        "Measure heater resistance against spec and watch sensor switching in live data.",
    ],
    "diesel": [
        "Read the Cummins engine module's own codes with a DRB III-type tool if available.",
        "Check battery voltage and the main engine grounds. Low voltage causes many 24-valve electronic codes.",
        "Inspect the grid heater relays and cables.",
    ],
    "fuel": [
        "Replace the fuel filter if it's due and drain the water separator.",
        "Measure lift pump (supply) pressure with a gauge at idle and under load against the manual spec.",
        "Check the injection pump wiring connector and grounds.",
    ],
}

# Owner's-manual-type specs (approximate; always confirm in your owner's manual or on the fill cap)
OWNER_SPECS = {
    "pentastar": [("Engine oil", "5W-20 or 0W-20 (per fill cap), MS-6395, about 6 qt with filter"),
                  ("Coolant", "Mopar OAT, 10 yr / 150k mi")],
    "hemi": [("Engine oil", "5.7: 5W-20 MS-6395 (early 3rd-gen: per manual), about 7 qt. 6.4 and 6.2 supercharged: 0W-40 per fill cap"),
             ("Coolant", "Mopar OAT, 10 yr / 150k mi")],
    "powertech": [("Engine oil", "5W-20 MS-6395 (3.7 about 5 qt, 4.7 about 6 qt)"),
                  ("Coolant", "Per manual (HOAT on early years, OAT later)")],
    "ecodiesel": [("Engine oil", "Diesel spec in the owner's manual only"), ("DEF", "API-certified DEF, sealed containers"),
                  ("Coolant", "Mopar OAT")],
    "cummins": [("Engine oil", "15W-40 diesel oil per manual spec, about 12 qt"), ("DEF", "API-certified DEF (2013+)"),
                ("Coolant", "Mopar OAT")],
    "magnum": [("Engine oil", "5W-30 or 10W-30 per manual/temperature (3.9 about 4 qt, 5.2/5.9 about 5 qt with filter)"),
               ("Coolant", "Per manual: green ethylene glycol on earlier vehicles, Mopar HOAT on later ones. Don't mix types")],
    "v10": [("Engine oil", "5W-30 or 10W-30 per manual/temperature, about 7 qt with filter"),
            ("Coolant", "Per manual: green ethylene glycol on earlier vehicles, Mopar HOAT on later ones. Don't mix types")],
    "cummins24": [("Engine oil", "15W-40 diesel-rated oil per manual, about 11-12 qt"),
                  ("Coolant", "Per manual (diesel-rated). Don't mix types")],
    "cummins12": [("Engine oil", "15W-40 diesel-rated oil per manual, about 11 qt"),
                  ("Coolant", "Per manual (diesel-rated). Don't mix types")],
    "cummins_cr": [("Engine oil", "15W-40 diesel oil per manual spec, about 12 qt"),
                   ("Coolant", "Per manual (diesel-rated). Don't mix types")],
    "hurricane": [("Engine oil", "The grade on the fill cap / owner's manual"),
                  ("Coolant", "Mopar OAT")],
}
OWNER_SPECS.update({
    "amc": [("Engine oil", "10W-30 or 5W-30 per manual/temperature, about 6 qt with filter (4.0)"),
            ("Coolant", "Per manual: green ethylene glycol on earlier models, Mopar HOAT on later ones. Don't mix types")],
    "chrysler4": [("Engine oil", "5W-30 per manual (about 4.5 qt with filter)"), ("Coolant", "Mopar HOAT on most years. Don't mix types"),
                  ("Timing belt", "Yes. Check your manual for the interval")],
    "mitsu_v6": [("Engine oil", "5W-30 per manual (about 4.5 qt with filter)"), ("Coolant", "Per manual. Don't mix types"),
                 ("Timing belt", "Yes (also drives the water pump). Check your manual")],
    "ohv_v6": [("Engine oil", "5W-30 or 5W-20 per fill cap (about 4.5-5 qt with filter)"), ("Coolant", "Mopar HOAT (OAT on later years)")],
    "lh_v6": [("Engine oil", "5W-30 or 5W-20 per fill cap (about 5-6 qt with filter)"), ("Coolant", "Mopar HOAT (OAT on later years)"),
              ("Timing", "3.2/3.5 SOHC: timing belt. 2.7 and 4.0: chain (the 2.7's water pump is chain-driven)")],
    "world": [("Engine oil", "5W-20 per fill cap (about 4.5 qt with filter)"), ("Coolant", "Mopar OAT")],
    "tigershark": [("Engine oil", "0W-20 per fill cap (about 5.5 qt with filter)"), ("Coolant", "Mopar OAT"),
                   ("Timing belt", "Yes. Check your manual for the interval")],
    "multiair": [("Engine oil", "5W-40 synthetic per fill cap (Chrysler MS-12991)"), ("Coolant", "Mopar OAT"),
                 ("Timing belt", "Yes. Check your manual for the interval")],
    "gme": [("Engine oil", "0W-20 or the grade on the fill cap (turbo engines are sensitive to oil quality)"), ("Coolant", "Mopar OAT")],
    "viper": [("Engine oil", "0W-40 or 10W-30 per manual and year (about 8-11 qt)"), ("Coolant", "Per manual. Don't mix types")],
    "crd": [("Engine oil", "Diesel spec in the owner's manual only"), ("Coolant", "Per manual")],
    "fiat_diesel": [("Engine oil", "Diesel spec in the owner's manual only"), ("Coolant", "Per manual")],
})
TRANS_SPECS = {
    "8speed": ("Transmission fluid", "ZF / Mopar 8&9 Speed ATF only; level set at temperature with a scan tool"),
    "rfe": ("Transmission fluid", "ATF+4; check hot on the dipstick"),
    "aisin": ("Transmission fluid", "Per manual (Aisin-specific ATF)"),
    "manual": ("Transmission fluid", "Per manual (G56 manual-transmission fluid)"),
    "auto4": ("Transmission fluid", "ATF+4 (replaces ATF+3); check hot on the dipstick"),
    "auto3": ("Transmission fluid", "ATF+4 (replaces ATF+3); check hot on the dipstick"),
    "nv4500": ("Transmission fluid", "Per manual (manual-transmission fluid for the NV4500)"),
    "nv5600": ("Transmission fluid", "Per manual (NV5600 fluid)"),
    "manual5": ("Transmission fluid", "Per manual"),
    "manual6o": ("Transmission fluid", "Per manual (manual-transmission fluid for your gearbox)"),
    "aw4": ("Transmission fluid", "Per manual (Dexron/Mercon-type ATF for the AW4); check hot on the dipstick"),
    "nag1": ("Transmission fluid", "Mopar ATF+4 or the Mercedes-spec fluid in the manual (no dipstick on many models)"),
    "fwd4": ("Transmission fluid", "ATF+4 (replaces ATF+3 and ATF+2); check hot on the dipstick"),
    "fwd6": ("Transmission fluid", "ATF+4 for the 62TE (check hot); Dart 6F24: the fluid in the manual"),
    "fwd9": ("Transmission fluid", "Mopar ZF 8&9 Speed ATF only; level set at temperature with a scan tool"),
    "cvt": ("Transmission fluid", "Mopar CVTF+4 only; never regular ATF"),
    "ecvt": ("Transmission fluid", "The hybrid transaxle fluid in the manual"),
}

def _is_classic(family, classic):
    return (family in CLASSIC_FAMILIES) if classic is None else classic


def lookup_code(text, family=None, classic=None):
    """Look up a typed code: 2-digit OBD-I flash code (1994-1995) or a P-code. Returns (title, body) or None."""
    t = text.strip().upper().replace(" ", "")
    if t.isdigit() and len(t) == 2:
        if t in OBD1_CODES:
            title, body = OBD1_CODES[t]
            return f"Flash code {t}: {title}", body
        return f"Flash code {t}", "Not in the built-in list of Chrysler OBD-I codes. Check your service manual."
    if len(t) == 4 and t.isalnum():
        t = "P" + t
    if len(t) == 5 and t[0] in "PCBU":
        desc, sev, advice, _ = describe_dtc(t, family, classic)
        steps = manual_steps(t, family, classic)
        body = advice + ("\n\nService-manual style steps:\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)) if steps else "")
        return f"{t}: {desc}", body
    return None

def manual_steps(code, family=None, classic=None):
    tags = describe_dtc(code, family, classic)[3]
    book = MANUAL_STEPS_CLASSIC if _is_classic(family, classic) else MANUAL_STEPS
    steps = []
    for t in tags:
        for s in book.get(t, []) or MANUAL_STEPS.get(t, []):
            if s not in steps:
                steps.append(s)
    return steps


SYSTEM_HINTS = {
    "P01": "Fuel & air metering", "P02": "Fuel injection", "P03": "Ignition / misfire",
    "P04": "Emission controls", "P05": "Speed / idle control / inputs", "P06": "Computer & outputs",
    "P07": "Transmission", "P08": "Transmission", "P09": "Transmission", "P0A": "Hybrid",
    "P1": "Chrysler/Stellantis-specific powertrain", "P2": "Powertrain (generic)", "P3": "Powertrain",
    "U0": "Network communication", "U1": "Network (manufacturer)", "B": "Body (airbags, lighting, doors)",
    "C": "Chassis (ABS, steering, suspension)",
}


def describe_dtc(code, family=None, classic=None):
    """Return (description, severity, advice, tags) with engine-specific notes appended."""
    first, second = (CLASSIC_DTC, DTC_DB) if _is_classic(family, classic) else (DTC_DB, CLASSIC_DTC)
    if code in first:
        desc, sev, advice, tags = first[code]
    elif code in second:
        desc, sev, advice, tags = second[code]
    elif "P0130" <= code <= "P0167" or code.startswith(("P219", "P2A0")):
        desc, sev, advice, tags = ("Oxygen / air-fuel sensor fault", 1, "O2 sensor, its heater fuse, or wiring. Bank 1 = odd cylinders; sensor 1 = before the converter.", ["o2"])
    else:
        hint = SYSTEM_HINTS.get(code[:3]) or SYSTEM_HINTS.get(code[:2]) or SYSTEM_HINTS.get(code[0], "Unknown system")
        desc, sev, advice, tags = (f"{hint} code (not in the built-in list)", 1 if code[0] in "BU" else 2, "Look up this exact code for your year, engine and model, and check the freeze frame for when it set.", [])
    notes = ENGINE_NOTES.get(family, {})
    extra = [notes[code]] if code in notes else []
    extra += [notes["*" + t] for t in tags if "*" + t in notes]
    if family in ALL_ENGINES_NOTE and tags:
        extra.append(ALL_ENGINES_NOTE[family])
    if extra:
        advice = advice + "\n\nFor your engine: " + " ".join(dict.fromkeys(extra))
    return desc, sev, advice, tags


# --------------------------------------------------------------------------------------
# Health analysis
# --------------------------------------------------------------------------------------
class Finding:
    def __init__(self, severity, title, detail, actions=(), tags=()):
        self.severity, self.title, self.detail = severity, title, detail
        self.actions, self.tags = list(actions), list(tags)


def _vals(history, pid):
    return [v for _, v in history.get(pid, []) if v is not None]


def health_score(findings):
    s = 100
    for f in findings:
        s -= {3: 25, 2: 10, 1: 3}.get(f.severity, 0)
    return max(0, s)


def analyze(dtcs, history, voltage, monitors, vehicle):
    family, kind = vehicle.family, vehicle.kind
    out = []
    if monitors and monitors.get("mil"):
        out.append(Finding(2, "Check-engine light is ON", f"The engine computer reports {monitors.get('dtc_count', '?')} emissions code(s).",
                           ["Fix the codes below. The light turns off by itself after repairs (or clear it afterwards)."]))
    active = {c for c, s, _ in dtcs if s != "Permanent"}
    for code, status, module in dtcs:
        if status == "Permanent" and code in active:
            continue
        desc, sev, advice, tags = describe_dtc(code, family)
        if status == "Pending":
            sev = max(1, sev - 1)
        out.append(Finding(sev, f"{code} ({status}, {module}) - {desc}", advice,
                           ["Manual-style check: " + s for s in manual_steps(code, family)[:3]], tags))

    if monitors:
        incomplete = [k for k, ok in monitors.get("monitors", {}).items() if not ok]
        if incomplete:
            out.append(Finding(1, "Emissions readiness monitors not complete",
                               "Incomplete: " + ", ".join(incomplete) + ". Normal right after a battery disconnect or code clear. An inspection station may refuse the vehicle until they finish.",
                               ["Drive normally for a few days (highway, city, and an overnight cold start) and check again."]))

    rpm = _vals(history, 0x0C)
    running = bool(rpm) and statistics.mean(rpm) > 400
    coolant = _vals(history, 0x05)
    warm = bool(coolant) and coolant[-1] >= 75

    def total_trim(s, l):
        sv, lv = _vals(history, s), _vals(history, l)
        return statistics.mean(sv[-30:]) + statistics.mean(lv[-30:]) if sv and lv else None

    if kind == "gas" and running and warm:
        b1, b2 = total_trim(0x06, 0x07), total_trim(0x08, 0x09)
        lean = [n for n, v in (("bank 1", b1), ("bank 2", b2)) if v is not None and v > 10]
        rich = [n for n, v in (("bank 1", b1), ("bank 2", b2)) if v is not None and v < -10]
        trims = ", ".join(f"{n} {v:+.1f}%" for n, v in (("B1", b1), ("B2", b2)) if v is not None)
        if lean:
            both = len(lean) == 2
            sev = 2 if any(v is not None and v > 20 for v in (b1, b2)) else 1
            out.append(Finding(sev, "Engine is running lean (" + " & ".join(lean) + ")",
                               f"Total fuel trims: {trims}. The computer is adding extra fuel to make up for it. " +
                               ("Both banks lean points to a shared cause: a vacuum leak, PCV, fuel pressure, or an intake air leak." if both else
                                "Only one bank lean points to that side: intake manifold gasket, an injector, or an exhaust leak ahead of that bank's O2 sensor."),
                               ["Have the intake smoke-tested (cheap and quick).", "Inspect the PCV and brake booster hoses for cracks.",
                                "If trims get worse under load, test fuel pressure."], ["lean"]))
        elif rich:
            out.append(Finding(1, "Engine is running rich (" + " & ".join(rich) + ")", f"Total fuel trims: {trims}.",
                               ["Check the air filter, look for leaking injectors, and check the upstream O2 sensors."], ["rich"]))
        elif b1 is not None:
            out.append(Finding(0, "Fuel trims look healthy", f"Total fuel trims: {trims} (within +/-10%)."))

    speed = _vals(history, 0x0D)
    if running and len(rpm) >= 15 and speed and max(speed[-15:]) == 0:
        idle = rpm[-15:]
        sd = statistics.pstdev(idle)
        if sd > 45:
            out.append(Finding(1, "Idle is unsteady", f"Idle RPM swings about +/-{sd:.0f} rpm (average {statistics.mean(idle):.0f}).",
                               ["Clean the throttle body.", "Check for vacuum leaks.", "If you also have misfire codes, check plugs and coils."] if kind == "gas"
                               else ["Possible injector imbalance or air in the fuel. Check the fuel filters."], ["misfire", "intake"]))

    runtime = _vals(history, 0x1F)
    if coolant:
        c = coolant[-1]
        if c > 112:
            out.append(Finding(3, "Engine is OVERHEATING", f"Coolant is {c:.0f} C ({c * 9 / 5 + 32:.0f} F).",
                               ["Pull over and let it cool. Don't open the radiator cap hot.", "Check coolant level, fan, water pump and thermostat."], ["cooling"]))
        elif runtime and runtime[-1] > 900 and c < 80 and running:
            out.append(Finding(1, "Engine isn't reaching normal temperature", f"Coolant is only {c:.0f} C after {runtime[-1] / 60:.0f} min.",
                               ["Thermostat is probably stuck open.", "It hurts fuel economy and heater output."], ["cooling"]))
        elif c >= 85:
            out.append(Finding(0, "Coolant temperature normal", f"{c:.0f} C ({c * 9 / 5 + 32:.0f} F)."))

    v = voltage
    mv = _vals(history, 0x42)
    if v is None and mv:
        v = mv[-1]
    if v is not None:
        if running:
            if v < 13.2:
                out.append(Finding(2, "Charging voltage is low", f"{v:.2f} V running (expect about 13.5-14.7 V).",
                                   ["Have the battery and alternator load-tested (most parts stores do it free).", "Clean and tighten battery terminals and ground straps."]
                                   + (["Diesels have two batteries. Test both, they should be replaced as a pair."] if kind == "diesel" else []), ["charging"]))
            elif v > 15.0:
                out.append(Finding(2, "Charging voltage is high", f"{v:.2f} V running, which can damage the battery and electronics.", ["Have the charging system tested."], ["charging"]))
            else:
                out.append(Finding(0, "Charging system OK", f"{v:.2f} V with the engine running."))
        else:
            if v < 12.2:
                out.append(Finding(2, "Battery is low", f"{v:.2f} V engine off (full is about 12.6 V).",
                                   ["Charge and load-test the battery. Check for parasitic drain if it keeps happening."], ["charging"]))
            else:
                out.append(Finding(0, "Battery voltage OK (engine off)", f"{v:.2f} V."))

    for pid, name in ((0x3C, "bank 1"), (0x3E, "bank 2")):
        ct = _vals(history, pid)
        if ct and max(ct) > 900:
            out.append(Finding(2, f"Catalytic converter very hot ({name})", f"{max(ct):.0f} C. Often caused by misfires or running rich.", [], ["cat", "misfire"]))

    if kind == "diesel":
        rail = _vals(history, 0x23)
        if running and rail and min(rail) < 20000:
            out.append(Finding(2, "Fuel rail pressure looks low", f"Lowest {min(rail) / 1000:.0f} MPa. Check fuel filters and supply.", [], ["fuel"]))
        if family in ("cummins24", "cummins12"):
            out.append(Finding(0, "Diesel reminder",
                               "Generic OBD-II sees only part of a 2nd-gen Cummins. For detailed engine data use a DRB III-type tool, and monitor boost, EGT and fuel supply pressure with gauges."))
        elif family == "cummins_cr":
            out.append(Finding(0, "Diesel reminder",
                               "Injector balance rates and detailed fuel data on the 5.9 common-rail need a pro scan tool. Gauges for EGT and boost help when towing."))
        else:
            out.append(Finding(0, "Diesel reminder",
                               "DPF soot load, regen status, DEF quality and EGR temps are manufacturer-specific. Use AlfaOBD/JScan/wiTECH to read them."))

    if rpm and not running:
        out.append(Finding(0, "Engine wasn't running during the scan", "Start the engine and scan again to check fuel trims, idle and charging."))
    out.sort(key=lambda f: -f.severity)
    return out


# --------------------------------------------------------------------------------------
# Maintenance (by engine family)
# --------------------------------------------------------------------------------------
OIL = {
    "pentastar": "the grade on the fill cap (5W-20 or 0W-20, Chrysler MS-6395), about 6 qt",
    "hemi": "5.7: 5W-20 MS-6395 (about 7 qt). 6.4: 0W-40 per the fill cap (about 7 qt)",
    "powertech": "5W-20 MS-6395 (3.7 about 5 qt, 4.7 about 6 qt)",
    "ecodiesel": "only the diesel oil spec in your owner's manual",
    "cummins": "15W-40 diesel oil meeting the manual's spec (about 12 qt)",
}

MAINTENANCE = [
    # (item, miles, months, families or 'any', notes)
    ("Engine oil & filter", 10000, 12, ["pentastar", "hemi", "powertech"], "Follow the oil-life monitor; change sooner for towing or short trips."),
    ("Engine oil & filter", 10000, 12, ["ecodiesel"], "Follow the oil-life monitor."),
    ("Engine oil & filter", 15000, 12, ["cummins"], "Follow the oil-life monitor; much shorter for heavy idling or towing."),
    ("Engine oil & filter", 5000, 6, ["chrysler4", "mitsu_v6", "ohv_v6", "lh_v6", "amc", "viper"], "Engines without an oil-life monitor: about every 3,000-5,000 mi or 6 months. Follow your manual."),
    ("Engine oil & filter", 10000, 12, ["world", "tigershark", "multiair", "gme"], "Follow the oil-life monitor. Check the level between changes."),
    ("Engine oil & filter", 10000, 12, ["crd", "fiat_diesel"], "Follow the oil-life monitor and the diesel oil spec in your manual."),
    ("Fuel filter", 20000, 24, ["crd", "fiat_diesel"], "Check your manual for the exact interval. Drain water when the light comes on."),
    ("Timing belt (and water pump)", 100000, 84, ["chrysler4", "mitsu_v6", "tigershark", "multiair"], "Check your manual for the exact interval. If the belt breaks, many of these engines suffer valve damage. Replace the water pump and tensioner at the same time."),
    ("Timing belt (3.2/3.5 SOHC V6 only)", 100000, 84, ["lh_v6"], "The 3.2/3.5 SOHC belt also drives the water pump. The 2.7 and 4.0 V6 use a timing chain instead."),
    ("Spark plugs", 30000, 0, ["chrysler4", "mitsu_v6", "ohv_v6", "lh_v6", "amc", "viper"], "Copper plugs: about 30k mi. Platinum or iridium: up to 100k. Check your manual for your plug type."),
    ("Spark plugs", 60000, 0, ["multiair", "gme"], "Turbo engines often need plugs sooner. Check your manual for the exact interval."),
    ("Fuel filter(s)", 20000, 24, ["ecodiesel"], "Check your manual for the exact interval. Drain the water separator when the light comes on."),
    ("Fuel filters (engine + frame water separator)", 15000, 12, ["cummins"], "Change both together. Drain the water separator regularly."),
    ("Crankcase vent (CCV) filter", 67500, 0, ["cummins"], "Commonly overlooked."),
    ("Valve lash adjustment", 150000, 0, ["cummins"], "Per the Cummins maintenance schedule."),
    ("Tire rotation", 7500, 6, "any", "Rotate at each oil change and check pressures monthly."),
    ("Engine air filter", 30000, 36, "any", "Sooner on dusty roads. Diesels: replace when the restriction indicator says so."),
    ("Cabin air filter", 15000, 12, "any", "Cheap DIY behind the glovebox."),
    ("Brake fluid flush", 0, 36, "any", "Brake fluid absorbs moisture, so flush about every 3 years."),
    ("Transmission fluid & filter", 60000, 0, "any", "Severe/towing schedule. 8-speed: Mopar 8&9 Speed ATF only, level set hot with a scan tool. RFE/Aisin and older automatics: ATF+4 / the spec in the manual. CVT: CVTF+4 only. 9-speed: ZF 8&9 Speed ATF only. The level must be checked the proper way."),
    ("Rear axle fluid", 60000, 0, "any", "Severe/towing schedule; use the gear oil in the manual."),
    ("Front axle & transfer case fluid (4x4)", 60000, 0, "any", "Severe/towing schedule; check the manual for fluid types."),
    ("Spark plugs", 100000, 0, ["pentastar", "hemi", "powertech", "world", "tigershark"], "Check your manual (iridium plugs are typically 100k). The 5.7 HEMI has 16 plugs."),
    ("Coolant flush", 150000, 120, "any", "OAT coolant: 10 years / 150k mi. Older vehicles may already be past it by age."),
    ("Serpentine belt & tensioner", 100000, 84, "any", "Replace if cracked or chirping."),
    ("Battery (or both batteries on diesels)", 0, 60, "any", "Typical life is 4-6 years. Load-test yearly after year 4."),
    ("Tires (age)", 0, 72, "any", "Replace tires older than about 6-10 years whatever the tread. The date code is on the sidewall."),
]


FWD_TRANS = {"fwd4", "fwd6", "fwd9", "cvt", "ecvt"}
_ONLY_BODY = {
    "Tonneau cover": ("pickup",),
    "Rear helper airbags / springs": ("pickup", "suv", "van"),
    "Rear helper springs / airbags": ("pickup", "suv", "van"),
    "Trailer brake controller": ("pickup", "suv", "van"),
    "Enable factory trailer brake controller (retrofit)": ("pickup", "suv", "van"),
    "Auxiliary transmission cooler / temp gauge": ("pickup", "suv", "van"),
    "Auxiliary transmission cooler": ("pickup", "suv", "van"),
    "Front axle & transfer case fluid (4x4)": ("pickup", "suv"),
    "Front end inspection (ball joints, tie rods, track bar)": ("pickup", "suv", "van"),
    "Front-end rebuild (ball joints, tie rods, track bar)": ("pickup", "suv", "van"),
    "Air suspension modes (aero / tire-jack / transport)": ("pickup", "suv"),
}


def _fits(vehicle, name):
    body = getattr(vehicle, "body", "pickup")
    if name in _ONLY_BODY and body not in _ONLY_BODY[name]:
        return False
    if name == "Rear axle fluid" and getattr(vehicle, "trans", "") in FWD_TRANS and body != "suv":
        return False  # front-wheel-drive cars and minivans have no rear axle to service
    return True


def _pick(vehicle, modern, classic):
    """Items for this vehicle: the general ('any') items of its era plus every item written for its
    engine family, so a 3rd-gen 5.9 Magnum gets modern general items and Magnum-specific ones."""
    general = classic if vehicle.classic else modern
    def fams(r):  # maintenance and upgrade rows keep families at [3], service rows at [5]
        return r[5] if len(r) == 6 else r[3]
    def name(r):  # upgrade rows keep the name at [1], the others at [0]
        return r[1] if len(r) == 7 else r[0]
    out = [r for r in general if fams(r) == "any"]
    for lst in (modern, classic):
        for r in lst:
            if fams(r) != "any" and vehicle.family in fams(r) and r not in out:
                out.append(r)
    return [r for r in out if _fits(vehicle, name(r))]


def maintenance_report(mileage, vehicle):
    today = datetime.date.today()
    year = vehicle.year or 2015
    age_months = max(0, (today.year - year) * 12 + today.month - 9)
    rows = [("SPEC", name, "Owner's manual (confirm)", val)
            for name, val in OWNER_SPECS[vehicle.family] + [TRANS_SPECS[vehicle.trans]]]
    big = (30000, 24) if vehicle.classic else (60000, 36)
    for item, miles, months, fams, notes in _pick(vehicle, MAINTENANCE, MAINTENANCE_CLASSIC):
        status, when = "OK", []
        major = miles >= big[0] or months >= big[1]
        if miles:
            last, nxt = (mileage // miles) * miles, (mileage // miles + 1) * miles
            when.append(f"every {miles:,} mi - next at {nxt:,} mi")
            if nxt - mileage <= miles * 0.1:
                status = "DUE SOON"
            elif major and last > 0:
                when.append(f"(was due at {last:,} mi; do it now if there's no record)")
                status = "CHECK RECORDS"
        if months:
            when.append(f"{'or ' if miles else ''}every {months // 12 if months >= 12 else months} {'yr' if months >= 12 else 'mo'}")
            if major and age_months >= months and status == "OK":
                status = "CHECK RECORDS"
                when.append(f"(vehicle is about {age_months // 12} yrs old)")
        rows.append((status, item, "; ".join(when), notes))
    return rows


# --------------------------------------------------------------------------------------
# Upgrades
# --------------------------------------------------------------------------------------
UPGRADES = [
    # (category, name, cost, families or 'any', tags, base priority, why)
    ("Reliability", "Updated oil filter housing + oil pressure sensor", "$150-400", ["pentastar"], ["oil"], 2, "The plastic housing commonly cracks and leaks. Use the latest revised part or a quality aluminum one."),
    ("Reliability", "Thermostat housing assembly", "$60-200", ["pentastar"], ["cooling"], 1, "A common leak and failure point, and the fix for P0128."),
    ("Reliability", "Stainless exhaust manifold studs/bolts", "$50-150 (+ labour)", ["hemi"], [], 1, "Broken manifold bolts (cold-start tick, exhaust leak) are extremely common on HEMI engines."),
    ("Reliability", "Lifter/cam inspection if ticking", "$1,500-3,500", ["hemi"], ["misfire"], 0, "If there's a persistent idle tick with a misfire, catch a failing lifter before it destroys the cam."),
    ("Reliability", "Cooling system refresh (radiator, hoses, thermostat, cap)", "$300-900", ["powertech"], ["cooling"], 1, "These older engines are easily damaged by overheating."),
    ("Reliability", "AGM battery (two on diesels)", "$180-600", "any", ["charging"], 1, "Handles deep discharges and cold cranking better. Check the group size for your vehicle."),
    ("Reliability", "Coil packs + spark plugs (OEM-spec)", "$150-700", ["pentastar", "hemi", "powertech", "world", "tigershark", "multiair", "gme", "ohv_v6", "lh_v6", "chrysler4", "mitsu_v6", "amc", "viper"], ["misfire"], 1, "Cheap coils and plugs are a common cause of repeat misfires."),
    ("Reliability", "Transmission service + TCM software update", "$250-500", "any", ["trans"], 1, "Fresh correct-spec fluid and filter, plus any dealer software update, improve shift quality on older vehicles."),
    ("Reliability", "Aftermarket lift pump / better fuel filtration", "$600-1,200", ["cummins"], ["fuel"], 0, "Popular on the 6.7 to protect the injection pump. Choose a non-emissions-affecting kit."),
    ("Reliability", "VGT turbo cleaning / actuator relearn", "$0-400", ["cummins"], ["turbo"], 1, "Fixes many sticking-vane underboost and exhaust-brake problems."),
    ("Reliability", "EGR cooler recall check", "$0", ["ecodiesel"], ["egr", "diesel"], 2, "Have a dealer run your VIN for open recalls."),
    ("Reliability", "Uconnect touchscreen digitizer replacement", "$60-150", "any", [], 0, "For vehicles with a touchscreen radio: if the screen 'ghost touches' or bubbles, the digitizer is a commonly reported, DIY-able fix."),
    ("Reliability", "Timing belt + water pump kit (if due or unknown)", "$400-1,100", ["chrysler4", "mitsu_v6", "tigershark", "multiair"], [], 2, "These engines use a timing belt. If there's no record of a change, do it: a broken belt usually means major engine damage."),
    ("Reliability", "Oil changes on a short interval + PCV check", "$0-60", ["lh_v6"], ["oil", "cooling"], 2, "The 2.7 V6 is commonly reported to sludge, and its internal water pump can leak coolant into the oil. Frequent oil changes and watching the coolant level protect it."),
    ("Reliability", "Exhaust manifold inspection / replacement", "$150-500", ["amc"], ["lean"], 1, "Cracked exhaust manifolds are commonly reported on 1999-2004 4.0 I6 engines and can cause lean codes and a tick."),
    ("Reliability", "MultiAir actuator ('brick') check", "$0-900", ["tigershark", "multiair"], ["misfire"], 0, "If one cylinder misfires with rough running and coils/plugs test good, the MultiAir actuator is a commonly reported cause."),
    ("Reliability", "Charge-air hose and coupler inspection", "$0-200", ["gme", "multiair", "hurricane"], ["turbo"], 1, "Loose or split turbo hoses cause underboost codes and poor power."),
    ("Diagnostics", "Smoke test of intake/EVAP", "$50-120 (shop)", ["pentastar", "hemi", "powertech", "world", "tigershark", "multiair", "gme", "ohv_v6", "lh_v6", "chrysler4", "mitsu_v6", "amc", "viper"], ["lean", "evap", "intake"], 1, "The fastest way to find vacuum and EVAP leaks."),
    ("Diagnostics", "AlfaOBD or JScan + a compatible adapter", "$50-120", "any", ["trans", "diesel", "turbo", "egr"], 1, "Reads every module, runs relearns, DPF regen and configuration changes (see the Vehicle Settings page)."),
    ("Towing", "Rear helper airbags / springs", "$200-500", "any", [], 0, "Levels the vehicle when towing; better headlight aim and braking balance."),
    ("Towing", "Trailer brake controller", "$80-300", "any", [], 0, "Needed for heavier trailers. Many trucks and SUVs are pre-wired for the factory unit."),
    ("Towing", "Auxiliary transmission cooler / temp gauge", "$150-400", "any", ["trans"], 0, "Cheap insurance for RFE transmissions that tow heavy."),
    ("Towing", "Performance brake pads + fresh fluid", "$150-350", "any", [], 0, "Big improvement when towing or on steep roads."),
    ("Efficiency", "Correct tire pressure & highway-rated tires", "$0-1,200", "any", [], 0, "Low pressure and aggressive tires cost 1-3 mpg."),
    ("Efficiency", "Tonneau cover", "$300-1,200", "any", [], 0, "A small highway mpg gain, plus bed security."),
    ("Comfort/Tech", "Headlight lens restoration or OEM-equivalent replacement", "$20-500", "any", [], 0, "Cloudy lenses cut light output a lot. Restore them, or replace with DOT-compliant OEM-equivalent assemblies."),
    ("Comfort/Tech", "Wireless CarPlay/Android Auto adapter or retrofit radio", "$80-700", "any", [], 0, "Older Uconnect units have no CarPlay. Adapters or retrofits modernize the cab."),
]


def upgrade_suggestions(vehicle, findings):
    tags = set()
    for f in findings:
        if f.severity >= 1:
            tags.update(f.tags)
    rows = []
    for cat, name, cost, fams, raise_tags, base, why in _pick(vehicle, UPGRADES, UPGRADES_CLASSIC):
        related = bool(tags.intersection(raise_tags))
        label = "Recommended now" if related else ("Recommended" if base >= 1 else "Optional")
        rows.append((base + (3 if related else 0), label, cat, name, cost,
                     ("[Related to something your scan found] " if related else "") + why))
    rows.sort(key=lambda r: (-r[0], r[2]))
    return rows


# --------------------------------------------------------------------------------------
# Configuration tweaks (performed with AlfaOBD / JScan / a tuner - NOT written by this app)
# --------------------------------------------------------------------------------------
TWEAKS = [
    # (name, module, tool, risk, notes, families/'any')
    ("Tire size / axle ratio (speedometer correction)", "BCM / PCM (proxy)", "AlfaOBD, JScan, or tuner", "Low",
     "Do this after changing tire size so the speedo, odometer, shift points and ABS are right. Run a proxy alignment afterwards.", "any"),
    ("Horn chirp on remote lock", "BCM", "AlfaOBD / JScan", "Low", "Enable or disable.", "any"),
    ("Auto door lock / unlock-in-park behaviour", "BCM", "AlfaOBD / JScan", "Low", "Lock speed and unlock when shifted into park.", "any"),
    ("TPMS placard pressure / low-pressure threshold", "TPMS / BCM", "AlfaOBD / JScan", "Low", "Set it to match load-range E tires or a towing pressure.", "any"),
    ("Enable retrofitted backup camera / park sensors", "Radio / BCM", "AlfaOBD / JScan", "Medium", "Only after installing the hardware.", "any"),
    ("Enable factory trailer brake controller (retrofit)", "ITBM / BCM", "AlfaOBD", "Medium", "Only after installing the factory module and wiring.", "any"),
    ("Air suspension modes (aero / tire-jack / transport)", "Air suspension module", "AlfaOBD", "Medium", "Only for vehicles with factory air suspension (for example Ram 1500 2013+, Grand Cherokee, Wagoneer).", "any"),
    ("Transmission quick-learn / adaptation reset", "TCM", "AlfaOBD / JScan / wiTECH", "Low", "Do it after a fluid change or valve body work for crisp shifts.", "any"),
    ("Electronic throttle / idle relearn", "PCM", "AlfaOBD / JScan", "Low", "After cleaning the throttle body.", ["pentastar", "hemi", "powertech", "world", "tigershark", "multiair", "gme", "ohv_v6", "lh_v6"]),
    ("Forced DPF regeneration", "ECM", "AlfaOBD / JScan", "Medium", "Service routine for soot codes. Follow the on-screen conditions (parked, temps, fuel level).", ["cummins", "ecodiesel"]),
    ("Exhaust brake behaviour (auto on startup)", "ECM", "AlfaOBD", "Low", "6.7 Cummins only.", ["cummins"]),
    ("Turbo VGT actuator relearn", "ECM", "AlfaOBD / JScan", "Low", "After cleaning or replacing the actuator.", ["cummins"]),
    ("Fuel injector codes (IQA) after injector replacement", "ECM", "AlfaOBD / wiTECH", "Medium", "Required when replacing diesel injectors.", ["cummins", "ecodiesel"]),
]


def tweaks_for(vehicle):
    return _pick(vehicle, TWEAKS, TWEAKS_CLASSIC)

# Maintenance, upgrades and service items for 1994-2002-era vehicles (and older engine families).
MAINTENANCE_CLASSIC = [
    # (item, miles, months, families or 'any', notes)
    ("Engine oil & filter", 3000, 3, ["magnum", "v10"], "Severe-service schedule (towing, short trips, dust): 3,000 mi. Normal use: per your owner's manual."),
    ("Engine oil & filter", 5000, 6, ["cummins24", "cummins12"], "Per your manual; shorter for heavy idling or towing."),
    ("Fuel filter / water separator", 15000, 12, ["cummins24", "cummins12"], "Drain the water separator regularly."),
    ("Lift pump / fuel supply pressure check", 15000, 12, ["cummins24"], "Low supply pressure is commonly linked to VP44 injection pump problems."),
    ("Valve lash check", 24000, 0, ["cummins24", "cummins12"], "Per the Cummins B-series maintenance schedule in your manual."),
    ("Spark plugs", 30000, 0, ["magnum", "v10"], "Per your manual; depends on plug type."),
    ("Distributor cap, rotor & plug wires", 60000, 0, ["magnum"], "Cracked caps and worn rotors cause misfires on these engines."),
    ("Distributor cap, rotor & plug wires (1994-1999 only)", 60000, 0, ["amc"], "1994-1999 AMC engines use a distributor. 2000 and later 4.0s have a coil rail, so skip this."),
    ("Plug wires & coil packs inspection", 60000, 0, ["v10"], ""),
    ("PCV valve", 30000, 0, ["magnum", "v10"], ""),
    ("Tire rotation", 6000, 6, "any", "Check pressures monthly."),
    ("Engine air filter", 15000, 12, "any", "Sooner on dusty roads. Diesels: replace when the restriction indicator says so."),
    ("Automatic transmission fluid, filter & band adjustment", 30000, 24, "any", "46RE/47RE: severe-service schedule. Use ATF+4 (it replaces ATF+3); bands adjusted per the manual."),
    ("Rear axle fluid", 30000, 0, "any", "Severe/towing schedule; use the gear oil in the manual (limited-slip additive if equipped)."),
    ("Front axle & transfer case fluid (4x4)", 30000, 0, "any", "Severe/towing schedule."),
    ("Front end inspection (ball joints, tie rods, track bar)", 15000, 12, "any", "Wear is common on high-mileage vehicles, especially 4x4. Grease all fittings."),
    ("Brake fluid flush", 0, 36, "any", "Brake fluid absorbs moisture; flush about every 3 years."),
    ("Coolant flush", 30000, 36, "any", "Green coolant: about every 3 years. Mopar HOAT (later vehicles): per your manual. Don't mix types."),
    ("Serpentine belt & tensioner", 60000, 60, "any", "Replace if cracked or chirping."),
    ("Battery (or both batteries on diesels)", 0, 60, "any", "Typical life 4-6 years."),
    ("Tires (age)", 0, 72, "any", "Replace tires older than about 6-10 years whatever the tread."),
]

UPGRADES_CLASSIC = [
    # (category, name, cost, families or 'any', tags, base priority, why)
    ("Reliability", "Intake manifold plenum ('belly pan') repair", "$150-500", ["magnum"], ["lean", "intake"], 1, "A leaking plenum gasket is commonly reported on 5.2/5.9 Magnums and causes vacuum leaks and oil consumption."),
    ("Reliability", "Distributor cap, rotor, plug wires & plugs", "$100-300", ["magnum"], ["misfire"], 1, "Fresh ignition parts cure many misfires and rough idles on these engines."),
    ("Reliability", "Coil packs, plug wires & plugs", "$200-500", ["v10"], ["misfire"], 1, "The usual fix for V10 misfires."),
    ("Reliability", "Exhaust manifold stud/gasket repair", "$150-600", ["v10"], [], 0, "Leaking or broken manifold studs are commonly reported on the V10."),
    ("Reliability", "Cooling refresh: thermostat, hoses, fan clutch, radiator", "$200-800", "any", ["cooling"], 1, "At 20+ years old, a tired cooling system is the top cause of overheating when towing."),
    ("Reliability", "Front-end rebuild (ball joints, tie rods, track bar)", "$400-1,500", "any", [], 1, "Worn front-end parts cause wander and shimmy. Have an alignment shop inspect it."),
    ("Reliability", "Transmission service + band adjustment", "$150-350", "any", ["trans"], 1, "Fresh ATF+4, a new filter and adjusted bands help these 4-speed automatics last."),
    ("Reliability", "Lift pump + fuel pressure gauge", "$300-800", ["cummins24"], ["fuel", "diesel"], 2, "Good fuel supply pressure protects the VP44 injection pump. A gauge lets you see a weak pump before it causes damage."),
    ("Reliability", "KDP (dowel pin) inspection & fix", "$30-150", ["cummins24", "cummins12"], [], 2, "A loose timing-cover dowel pin can cause serious damage. Securing it is a common, inexpensive preventive repair."),
    ("Reliability", "Grid heater relay & cable inspection", "$50-200", ["cummins24", "cummins12"], ["diesel"], 0, "Helps cold starts."),
    ("Reliability", "Battery (two on diesels) + clean cables and grounds", "$150-500", "any", ["charging"], 1, "Old cables and grounds cause many electrical gremlins on vehicles this age."),
    ("Monitoring", "Pyrometer (EGT), boost & transmission temp gauges", "$150-500", ["cummins24", "cummins12"], [], 1, "These diesels have little on-board monitoring. Gauges help you protect the engine and transmission when towing."),
    ("Monitoring", "Transmission temperature gauge", "$60-200", ["magnum", "v10"], ["trans"], 0, "Useful when towing with a 4-speed automatic."),
    ("Diagnostics", "Smoke test of the intake/EVAP", "$50-120 (shop)", ["magnum", "v10"], ["lean", "evap", "intake"], 1, "The fastest way to find vacuum and EVAP leaks."),
    ("Diagnostics", "Pro scan tool with Chrysler J1850/SCI support", "$100-400", "any", ["diesel", "trans"], 0, "Reads module data generic OBD-II can't, such as Cummins engine data and ABS."),
    ("Towing", "Auxiliary transmission cooler", "$100-300", "any", ["trans"], 0, "Cheap insurance for 4-speed automatics that tow."),
    ("Towing", "Rear helper springs / airbags", "$200-500", "any", [], 0, "Levels the vehicle when towing."),
    ("Towing", "Trailer brake controller", "$60-200", "any", [], 0, "Needed for heavier trailers."),
    ("Towing", "Brake refresh (pads/shoes, hoses, fluid)", "$200-600", "any", [], 0, "Old rubber brake hoses and fluid reduce braking performance."),
    ("Efficiency", "Correct tire pressure & highway-rated tires", "$0-1,200", "any", [], 0, "Low pressure and aggressive tires cost mpg."),
    ("Comfort/Tech", "Headlight lens restoration or DOT-compliant replacements", "$20-300", "any", [], 0, "Cloudy lenses cut light output a lot."),
    ("Comfort/Tech", "Aftermarket stereo with Bluetooth", "$100-500", "any", [], 0, "Adds hands-free calling and music to an older cab."),
    ("Comfort/Tech", "Dash cover (for a cracked dash)", "$50-250", "any", [], 0, "Cracked dash pads are very common at this age."),
]

TWEAKS_CLASSIC = [
    # (name, module, tool, risk, notes, families/'any')
    ("Speedometer correction after a tire or gear change", "Speedometer pinion / engine computer", "Pinion gear or pro scan tool", "Low",
     "Many older vehicles are corrected with a different speedometer pinion gear; others need the computer's tire-size setting changed with a pro tool.", "any"),
    ("Transmission band adjustment (46RE/47RE)", "Transmission", "Hand tools + service manual", "Low",
     "Front and rear band adjustment is normal service when changing the fluid. Follow the manual's torque and back-off specs.", "any"),
    ("Clear learned memory (battery disconnect)", "Engine computer", "Disconnect battery", "Low",
     "Erases learned fuel trims and emissions readiness. Often needed after repairs. Drive normally afterwards so it relearns.", "any"),
    ("Idle relearn after throttle body cleaning", "Engine computer", "Per service manual", "Low",
     "Follow the manual's procedure after cleaning the throttle body or idle air control motor.", ["magnum", "v10"]),
    ("Crank position relearn (P1398)", "Engine computer", "Pro scan tool or drive cycle", "Low",
     "Needed after a crank sensor, computer or some engine repairs.", ["magnum", "v10"]),
    ("Throttle position sensor check / adjustment", "Engine computer", "Multimeter + service manual", "Low",
     "A worn TPS causes surging and erratic shifting. Check voltage against the manual spec.", ["magnum", "v10"]),
    ("Accelerator pedal position sensor (APPS) adjustment", "24-valve Cummins", "Multimeter + service manual", "Low",
     "An out-of-spec or worn APPS is commonly linked to surging and idle complaints.", ["cummins24"]),
]
