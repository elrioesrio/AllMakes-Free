"""
Vehicle data for Dodge, Ram, Chrysler and Jeep cars, minivans, SUVs, vans and pickups, 1994 on.

- 1994-1995: OBD-I on most models (no OBD-II port). The app looks up flash codes instead.
- 1996 to about 2007: OBD-II over SAE J1850 VPW. Most of these don't report their VIN.
- About 2005 on: CAN. 2018 and newer often add a Secure Gateway that blocks clearing codes.

Ram pickups keep their own generation logic (2nd-5th gen). Every other model comes from CATALOG,
which lists each model's years and the engines it was offered with. The catalog is best effort:
the user can override anything in the Vehicle card.
"""
import datetime

LATEST_YEAR = datetime.date.today().year + 1  # new model years go on sale the year before
L = LATEST_YEAR

ENGINES = {
    # key: (label, kind, family, (first year, last year), boosted)
    # Ram pickup engines
    "3.9": ("3.9L V6 Magnum", "gas", "magnum", (1994, 2003), False),
    "5.2": ("5.2L V8 Magnum (318)", "gas", "magnum", (1994, 2001), False),
    "5.9": ("5.9L V8 Magnum (360)", "gas", "magnum", (1994, 2003), False),
    "8.0": ("8.0L V10 Magnum", "gas", "v10", (1994, 2003), False),
    "5.9cum12": ("5.9L Cummins 12-valve", "diesel", "cummins12", (1994, 1998), True),
    "5.9cum24": ("5.9L Cummins 24-valve (VP44)", "diesel", "cummins24", (1998, 2002), True),
    "3.7": ("3.7L V6 PowerTech", "gas", "powertech", (2002, 2012), False),
    "4.7": ("4.7L V8 PowerTech", "gas", "powertech", (1999, 2013), False),
    "5.7": ("5.7L V8 HEMI", "gas", "hemi", (2003, L), False),
    "8.3": ("8.3L V10 (SRT-10)", "gas", "v10", (2004, 2006), False),
    "5.9cr": ("5.9L Cummins common-rail", "diesel", "cummins_cr", (2003, 2007), True),
    "6.7": ("6.7L I6 Cummins Turbo Diesel (HD)", "diesel", "cummins", (2007, L), True),
    "3.6": ("3.6L V6 Pentastar", "gas", "pentastar", (2011, L), False),
    "6.4": ("6.4L V8 HEMI (392)", "gas", "hemi", (2011, L), False),
    "3.0": ("3.0L V6 EcoDiesel", "diesel", "ecodiesel", (2014, 2023), True),
    "6.2": ("6.2L supercharged HEMI (Hellcat / Trackhawk / TRX)", "gas", "hemi", (2015, 2024), True),
    "3.0h": ("3.0L I6 Hurricane twin-turbo", "gas", "hurricane", (2022, L), True),
    # Cars, minivans, SUVs and vans
    "6.1": ("6.1L V8 HEMI (SRT8)", "gas", "hemi", (2005, 2010), False),
    "2.5amc": ("2.5L I4 (AMC)", "gas", "amc", (1994, 2002), False),
    "4.0i6": ("4.0L I6 (AMC)", "gas", "amc", (1994, 2006), False),
    "2.0n": ("2.0L I4 (SOHC / DOHC)", "gas", "chrysler4", (1995, 2005), False),
    "2.4": ("2.4L I4 DOHC", "gas", "chrysler4", (1995, 2010), False),
    "2.4t": ("2.4L I4 turbo (SRT-4 / PT Cruiser GT)", "gas", "chrysler4", (2003, 2009), True),
    "mitsu": ("2.5L / 3.0L V6 (Mitsubishi)", "gas", "mitsu_v6", (1994, 2005), False),
    "3.3": ("3.3L V6 (OHV)", "gas", "ohv_v6", (1994, 2010), False),
    "3.8": ("3.8L V6 (OHV)", "gas", "ohv_v6", (1994, 2011), False),
    "2.7": ("2.7L V6 DOHC", "gas", "lh_v6", (1998, 2010), False),
    "3.5": ("3.2L / 3.5L V6 SOHC", "gas", "lh_v6", (1994, 2010), False),
    "4.0v6": ("4.0L V6 SOHC", "gas", "lh_v6", (2007, 2011), False),
    "2.0w": ("1.8L / 2.0L I4 World Engine", "gas", "world", (2007, 2017), False),
    "2.4w": ("2.4L I4 World Engine", "gas", "world", (2007, 2020), False),
    "ts": ("2.0L / 2.4L I4 Tigershark MultiAir", "gas", "tigershark", (2013, 2023), False),
    "1.4t": ("1.4L I4 MultiAir turbo", "gas", "multiair", (2013, 2018), True),
    "1.3t": ("1.3L I4 turbo", "gas", "gme", (2019, 2023), True),
    "2.0t": ("2.0L I4 turbo (Hurricane 4)", "gas", "gme", (2018, L), True),
    "2.0phev": ("2.0L I4 turbo 4xe plug-in hybrid", "gas", "gme", (2021, L), True),
    "1.3phev": ("1.3L I4 turbo plug-in hybrid", "gas", "gme", (2024, L), True),
    "3.6phev": ("3.6L V6 Pentastar plug-in hybrid", "gas", "pentastar", (2017, L), False),
    "3.2p": ("3.2L V6 Pentastar", "gas", "pentastar", (2014, 2023), False),
    "8.0vip": ("8.0L / 8.3L / 8.4L V10 (Viper)", "gas", "viper", (1994, 2017), False),
    "2.8crd": ("2.8L I4 CRD diesel", "diesel", "crd", (2005, 2006), True),
    "3.0crd": ("3.0L V6 CRD diesel", "diesel", "crd", (2007, 2008), True),
    "3.0pm": ("3.0L I4 EcoDiesel (ProMaster)", "diesel", "fiat_diesel", (2014, 2017), True),
}
ENGINE_LABELS = {v[0]: k for k, v in ENGINES.items()}

MAKES = ["Dodge", "Ram", "Chrysler", "Jeep"]
TRUCKS = ["1500", "2500", "3500", "1500 Classic"]          # Ram pickups (generation logic)
DODGE_RAM = {"Ram 1500": "1500", "Ram 2500": "2500", "Ram 3500": "3500"}  # how they appear under Dodge
HD = ("2500", "3500")
MODELS = TRUCKS  # kept for older callers

# Engines per Ram pickup: (engine, first, last)
_LD = [("3.9", 1994, 2003), ("5.2", 1994, 2001), ("5.9", 1994, 2003), ("8.0", 1994, 2002), ("3.7", 2002, 2012),
       ("4.7", 2002, 2013), ("5.7", 2003, L), ("8.3", 2004, 2006), ("3.6", 2013, L), ("3.0", 2014, 2023),
       ("6.2", 2021, 2024), ("3.0h", 2025, L)]
_HDE = [("5.9", 1994, 2003), ("8.0", 1994, 2003), ("5.9cum12", 1994, 1998), ("5.9cum24", 1998, 2002),
        ("5.7", 2003, L), ("5.9cr", 2003, 2007), ("6.7", 2007, L), ("6.4", 2014, L)]

# make -> list of (model, first year, last year, body, [(engine, first, last)], [(until year, transmission)])
# A transmission list of None uses the Ram pickup rules in guess_trans().
CATALOG = {
    "Ram": [
        ("1500", 1994, L, "pickup", _LD, None),
        ("2500", 1994, L, "pickup", _HDE, None),
        ("3500", 1994, L, "pickup", _HDE, None),
        ("1500 Classic", 2019, 2024, "pickup", [("3.6", 2019, 2024), ("5.7", 2019, 2024)], None),
        ("Dakota", 2011, 2011, "pickup", [("3.7", 2011, 2011), ("4.7", 2011, 2011)], [(L, "rfe")]),
        ("ProMaster", 2014, L, "van", [("3.6", 2014, L), ("3.0pm", 2014, 2017)], [(2019, "fwd6"), (L, "fwd9")]),
        ("ProMaster City", 2015, 2022, "van", [("ts", 2015, 2022)], [(L, "fwd9")]),
    ],
    "Dodge": [
        ("Ram 1500", 1994, 2010, "pickup", _LD, None),
        ("Ram 2500", 1994, 2010, "pickup", _HDE, None),
        ("Ram 3500", 1994, 2010, "pickup", _HDE, None),
        ("Dakota", 1994, 2010, "pickup", [("2.5amc", 1994, 2002), ("3.9", 1994, 2003), ("5.2", 1994, 1999),
                                          ("5.9", 1998, 2003), ("4.7", 2000, 2010), ("3.7", 2004, 2010)],
         [(2003, "auto4"), (L, "rfe")]),
        ("Ram Van", 1994, 2003, "van", [("3.9", 1994, 2003), ("5.2", 1994, 2003), ("5.9", 1994, 2003)], [(L, "auto4")]),
        ("Neon", 1995, 2005, "car", [("2.0n", 1995, 2005), ("2.4t", 2003, 2005)], [(L, "fwd4")]),
        ("Caliber", 2007, 2012, "car", [("2.0w", 2007, 2012), ("2.4w", 2007, 2012)], [(L, "cvt")]),
        ("Dart", 2013, 2016, "car", [("1.4t", 2013, 2016), ("ts", 2013, 2016)], [(L, "fwd6")]),
        ("Stratus", 1995, 2006, "car", [("2.0n", 1995, 2000), ("2.4", 1995, 2006), ("mitsu", 1995, 2005),
                                         ("2.7", 2001, 2006)], [(L, "fwd4")]),
        ("Avenger", 1995, 2000, "car", [("2.0n", 1995, 2000), ("mitsu", 1995, 2000)], [(L, "fwd4")]),
        ("Avenger", 2008, 2014, "car", [("2.4w", 2008, 2014), ("2.7", 2008, 2010), ("3.5", 2008, 2010),
                                         ("3.6", 2011, 2014)], [(2010, "fwd4"), (L, "fwd6")]),
        ("Intrepid", 1994, 2004, "car", [("3.3", 1994, 1997), ("3.5", 1994, 2004), ("2.7", 1998, 2004)], [(L, "fwd4")]),
        ("Charger", 2006, L, "car", [("2.7", 2006, 2010), ("3.5", 2006, 2010), ("3.6", 2011, 2023), ("5.7", 2006, 2023),
                                      ("6.1", 2006, 2010), ("6.4", 2012, 2023), ("6.2", 2015, 2023), ("3.0h", 2025, L)],
         [(2010, "nag1"), (L, "8speed")]),
        ("Challenger", 2008, 2023, "car", [("3.5", 2009, 2010), ("3.6", 2011, 2023), ("5.7", 2009, 2023),
                                            ("6.1", 2008, 2010), ("6.4", 2011, 2023), ("6.2", 2015, 2023)],
         [(2010, "nag1"), (L, "8speed")]),
        ("Magnum", 2005, 2008, "car", [("2.7", 2005, 2008), ("3.5", 2005, 2008), ("5.7", 2005, 2008), ("6.1", 2006, 2008)],
         [(L, "nag1")]),
        ("Viper", 1994, 2010, "car", [("8.0vip", 1994, 2010)], [(L, "manual6o")]),
        ("Viper", 2013, 2017, "car", [("8.0vip", 2013, 2017)], [(L, "manual6o")]),
        ("Caravan", 1994, 2007, "van", [("2.4", 1996, 2007), ("mitsu", 1994, 2000), ("3.3", 1994, 2007),
                                         ("3.8", 1994, 2007)], [(L, "fwd4")]),
        ("Grand Caravan", 1994, 2020, "van", [("mitsu", 1994, 2000), ("3.3", 1994, 2010), ("3.8", 1994, 2010),
                                               ("4.0v6", 2008, 2010), ("3.6", 2011, 2020)], [(2007, "fwd4"), (L, "fwd6")]),
        ("Journey", 2009, 2020, "suv", [("2.4w", 2009, 2020), ("3.5", 2009, 2010), ("3.6", 2011, 2019)],
         [(2010, "fwd4"), (L, "fwd6")]),
        ("Nitro", 2007, 2011, "suv", [("3.7", 2007, 2011), ("4.0v6", 2007, 2011)], [(L, "rfe")]),
        ("Durango", 1998, 2009, "suv", [("3.9", 1998, 2000), ("5.2", 1998, 2001), ("5.9", 1998, 2003),
                                         ("4.7", 1999, 2009), ("3.7", 2004, 2009), ("5.7", 2004, 2009)],
         [(2003, "auto4"), (L, "rfe")]),
        ("Durango", 2011, L, "suv", [("3.6", 2011, L), ("5.7", 2011, L), ("6.4", 2018, L), ("6.2", 2021, 2025)],
         [(2013, "nag1"), (L, "8speed")]),
        ("Hornet", 2023, L, "suv", [("2.0t", 2023, L), ("1.3phev", 2024, L)], [(L, "fwd9")]),
    ],
    "Chrysler": [
        ("Town & Country", 1994, 2016, "van", [("3.3", 1994, 2010), ("3.8", 1994, 2010), ("4.0v6", 2008, 2010),
                                                ("3.6", 2011, 2016)], [(2007, "fwd4"), (L, "fwd6")]),
        ("Voyager", 2000, 2003, "van", [("2.4", 2000, 2003), ("mitsu", 2000, 2000), ("3.3", 2000, 2003)], [(L, "fwd4")]),
        ("Voyager", 2020, 2025, "van", [("3.6", 2020, 2025)], [(L, "fwd9")]),
        ("Pacifica", 2004, 2008, "suv", [("3.5", 2004, 2008), ("3.8", 2007, 2008), ("4.0v6", 2007, 2008)], [(L, "fwd4")]),
        ("Pacifica", 2017, L, "van", [("3.6", 2017, L), ("3.6phev", 2017, L)], [(L, "fwd9")]),
        ("Concorde", 1994, 2004, "car", [("3.3", 1994, 1997), ("3.5", 1994, 2004), ("2.7", 1998, 2004)], [(L, "fwd4")]),
        ("LHS", 1994, 2001, "car", [("3.5", 1994, 2001)], [(L, "fwd4")]),
        ("300M", 1999, 2004, "car", [("3.5", 1999, 2004)], [(L, "fwd4")]),
        ("300", 2005, 2023, "car", [("2.7", 2005, 2010), ("3.5", 2005, 2010), ("3.6", 2011, 2023), ("5.7", 2005, 2023),
                                     ("6.1", 2005, 2010), ("6.4", 2012, 2023)], [(2010, "nag1"), (L, "8speed")]),
        ("Cirrus", 1995, 2000, "car", [("2.4", 1995, 2000), ("mitsu", 1995, 2000)], [(L, "fwd4")]),
        ("Sebring", 1995, 2010, "car", [("2.0n", 1995, 2000), ("2.4", 1995, 2006), ("2.4w", 2007, 2010),
                                         ("mitsu", 1995, 2005), ("2.7", 2001, 2010), ("3.5", 2007, 2010)], [(L, "fwd4")]),
        ("200", 2011, 2017, "car", [("2.4w", 2011, 2014), ("ts", 2015, 2017), ("3.6", 2011, 2017)],
         [(2014, "fwd6"), (L, "fwd9")]),
        ("PT Cruiser", 2001, 2010, "car", [("2.4", 2001, 2010), ("2.4t", 2003, 2009)], [(L, "fwd4")]),
        ("Aspen", 2007, 2009, "suv", [("4.7", 2007, 2009), ("5.7", 2007, 2009)], [(L, "rfe")]),
    ],
    "Jeep": [
        ("Wrangler", 1994, L, "suv", [("2.5amc", 1994, 2002), ("4.0i6", 1994, 2006), ("2.4", 2003, 2006),
                                       ("3.8", 2007, 2011), ("3.6", 2012, L), ("2.0t", 2018, L), ("2.0phev", 2021, L),
                                       ("3.0", 2020, 2023), ("6.4", 2021, 2024)],
         [(2002, "auto3"), (2011, "rfe"), (2017, "nag1"), (L, "8speed")]),
        ("Cherokee", 1994, 2001, "suv", [("2.5amc", 1994, 2000), ("4.0i6", 1994, 2001)], [(L, "aw4")]),
        ("Cherokee", 2014, 2023, "suv", [("ts", 2014, 2023), ("3.2p", 2014, 2023), ("2.0t", 2019, 2023)], [(L, "fwd9")]),
        ("Grand Cherokee", 1994, L, "suv", [("4.0i6", 1994, 2004), ("5.2", 1994, 1998), ("5.9", 1998, 1998),
                                             ("4.7", 1999, 2009), ("3.7", 2005, 2010), ("5.7", 2005, L), ("6.1", 2006, 2010),
                                             ("3.0crd", 2007, 2008), ("3.6", 2011, L), ("6.4", 2012, 2021),
                                             ("3.0", 2014, 2019), ("6.2", 2018, 2021), ("2.0phev", 2022, L), ("2.0t", 2025, L)],
         [(2004, "auto4"), (2010, "rfe"), (2013, "nag1"), (L, "8speed")]),
        ("Liberty", 2002, 2012, "suv", [("2.4", 2002, 2005), ("3.7", 2002, 2012), ("2.8crd", 2005, 2006)], [(L, "rfe")]),
        ("Commander", 2006, 2010, "suv", [("3.7", 2006, 2010), ("4.7", 2006, 2009), ("5.7", 2006, 2010)], [(L, "rfe")]),
        ("Compass", 2007, 2016, "suv", [("2.0w", 2007, 2016), ("2.4w", 2007, 2016)], [(L, "cvt")]),
        ("Compass", 2017, L, "suv", [("ts", 2017, 2022), ("2.0t", 2023, L)], [(L, "fwd9")]),
        ("Patriot", 2007, 2017, "suv", [("2.0w", 2007, 2017), ("2.4w", 2007, 2017)], [(L, "cvt")]),
        ("Renegade", 2015, 2023, "suv", [("1.4t", 2015, 2018), ("ts", 2015, 2021), ("1.3t", 2019, 2023)], [(L, "fwd9")]),
        ("Gladiator", 2020, L, "pickup", [("3.6", 2020, L), ("3.0", 2021, 2023)], [(L, "8speed")]),
        ("Wagoneer", 2022, L, "suv", [("5.7", 2022, 2023), ("3.0h", 2023, L)], [(L, "8speed")]),
        ("Grand Wagoneer", 2022, L, "suv", [("6.4", 2022, 2023), ("3.0h", 2023, L)], [(L, "8speed")]),
    ],
}

TRANSMISSIONS = {
    "8speed": "8-speed automatic (845RE / 8HP50 / 8HP70 / 8HP75)",
    "rfe": "RFE automatic (42RLE / 45RFE / 545RFE / 65RFE / 66RFE / 68RFE)",
    "aisin": "Aisin AS69RC 6-speed (HD high-output Cummins)",
    "auto4": "4-speed automatic (42RE / 44RE / 46RE / 47RE / 48RE)",
    "auto3": "3-speed automatic (30RH / 32RH / 36RH)",
    "aw4": "4-speed automatic (AW4)",
    "nag1": "5-speed automatic (W5A580 / NAG1)",
    "fwd4": "3- or 4-speed front-drive automatic (31TH / 41TE / 40TE / 42LE)",
    "fwd6": "6-speed front-drive automatic (62TE / 6F24)",
    "fwd9": "9-speed automatic (948TE)",
    "cvt": "CVT automatic",
    "ecvt": "eFlite hybrid transaxle (plug-in hybrid)",
    "manual": "6-speed manual (G56)",
    "nv5600": "6-speed manual (NV5600)",
    "nv4500": "5-speed manual (NV4500)",
    "manual5": "5-speed manual (NV3500 / AX15 / NV3550 / others)",
    "manual6o": "6-speed manual (Tremec / NSG370 / D478 / others)",
}
TRANS_LABELS = {v: k for k, v in TRANSMISSIONS.items()}

GEN_NAMES = {2: "2nd gen", 3: "3rd gen", 4: "4th gen", 5: "5th gen"}
CLASSIC_FAMILIES = {"magnum", "v10", "cummins12", "cummins24"}


def truck_model(make, model):
    """'1500' / '2500' / '3500' / '1500 Classic' for a Ram pickup, else None."""
    if make == "Ram" and model in TRUCKS:
        return model
    if make == "Dodge" and model in DODGE_RAM:
        return DODGE_RAM[model]
    return None


def entry(make, model, year):
    """The catalog row for this make/model in this year (or the closest one by year)."""
    rows = [r for r in CATALOG.get(make, []) if r[0] == model]
    if not rows:
        return None
    for r in rows:
        if year and r[1] <= year <= r[2]:
            return r
    return min(rows, key=lambda r: abs((year or r[1]) - r[1]))


def models_for(make, year=None):
    """Model names sold by this make in this year (all of them if the year is unknown)."""
    out = []
    for r in CATALOG.get(make, []):
        if (not year or r[1] <= year <= r[2]) and r[0] not in out:
            out.append(r[0])
    return out


def engines_for(make, model, year=None):
    """Engine keys offered in this make/model/year (all its engines if none match the year)."""
    e = entry(make, model, year)
    if not e:
        return list(ENGINES)
    keys = [k for k, a, b in e[4] if not year or a <= year <= b]
    return keys or [k for k, _a, _b in e[4]]


def generation(year, model):
    """2-5 for the Ram pickup generation (Ram 1500 Classic counts as 4th gen)."""
    if not year:
        return 4
    if model == "1500 Classic":
        return 4
    if model in HD:
        return 2 if year <= 2002 else 3 if year <= 2009 else 4 if year <= 2018 else 5
    return 2 if year <= 2001 else 3 if year <= 2008 else 4 if year <= 2018 else 5


# VIN position 8 -> engine key. Ram pickups by generation; other 2011+ models share many codes.
VIN_ENGINE = {
    2: {"X": "3.9", "Y": "5.2", "Z": "5.9", "W": "8.0"},
    3: {"K": "3.7", "N": "4.7", "D": "5.7", "Z": "5.9", "W": "8.0", "H": "8.3", "C": "5.9cr", "L": "6.7"},
    4: {"K": "3.7", "P": "4.7", "G": "3.6", "T": "5.7", "J": "6.4", "M": "3.0", "L": "6.7", "C": "6.7"},
    5: {"G": "3.6", "T": "5.7", "J": "6.4", "M": "3.0", "L": "6.7"},
}
VIN_ENGINE_2011 = {"G": "3.6", "T": "5.7", "J": "6.4", "M": "3.0", "9": "6.2", "B": "ts", "X": "3.0h",
                   "N": "2.0t", "P": "3.2p", "7": "2.0phev", "K": "3.7"}

# 2011+ VIN characters 4-6 (or 4-5) -> model, for the common models. Checked against the catalog by year.
VIN_MODEL_2011 = {
    "CDX": "Charger", "CDZ": "Challenger", "CDF": "Dart", "CCA": "300", "CCB": "200", "CCC": "200",
    "RDJ": "Durango", "RDG": "Grand Caravan", "PDC": "Journey", "RC1": "Pacifica",
    "RJ": "Grand Cherokee", "HJ": "Wrangler", "GJ": "Wrangler", "AJ": "Wrangler", "BJ": "Wrangler",
    "PJ": "Cherokee", "NJP": "Patriot", "NJ": "Compass", "CJ": "Renegade", "JJ": "Gladiator", "SJ": "Wagoneer",
}


def vin_model(vin, make, year):
    """Model name from a 2011+ VIN, if it's one this table knows and the make sold it that year."""
    if not (vin and year and year >= 2011):
        return None
    v = vin.upper()
    for key in (v[3:6], v[3:5]):
        m = VIN_MODEL_2011.get(key)
        if m == "Pacifica" and year <= 2016:
            m = "Town & Country"
        if m and m in models_for(make, year):
            return m
    return None


_LETTERS = "ABCDEFGHJKLMNPRSTVWXY"  # VIN year letters (no I, O, Q, U, Z)

# World manufacturer identifiers (first 3 VIN characters), up to the 2010 model year
_WMI_OLD = {
    "Jeep": ("1J4", "1J8", "1J7", "2J4"),
    "Dodge": ("1B3", "2B3", "3B3", "1B4", "2B4", "1D4", "2D4", "1D8", "2D8", "2D3", "3D4", "1D5"),
    "Chrysler": ("1C3", "2C3", "3C3", "1C4", "2C4", "3C4", "1A4", "2A4", "1A8", "2A8", "3A4", "3A8"),
    "Ram": ("1B7", "3B7", "1D7", "3D7", "1B6", "3B6", "2B7", "2B6", "1D3", "3D3", "1D6", "3D6", "1D2"),
}
_STELLANTIS_WMI = ("1C", "2C", "3C", "ZAC", "ZFB")  # 2011+ (plus Italian-built Renegade / ProMaster City)


def vin_year(vin):
    """Model year from the 10th character. For North American vehicles a letter in position 7
    means 2010-2039, a digit means 1980-2009."""
    c = vin[9].upper()
    if c.isdigit():
        return 2000 + int(c) if c != "0" else None
    if c not in _LETTERS:
        return None
    return (2010 if vin[6].isalpha() else 1980) + _LETTERS.index(c)


def vin_make(vin, year):
    """Best guess at the brand from the VIN, or None."""
    v = vin.upper()
    if year and year >= 2011 and v.startswith(_STELLANTIS_WMI):
        if v.startswith("ZAC"):
            return "Jeep"
        if v.startswith("ZFB"):
            return "Ram"
        return {"J": "Jeep", "D": "Dodge", "C": "Chrysler", "R": "Ram"}.get(v[4])
    for make, wmis in _WMI_OLD.items():
        if v[:3] in wmis:
            return make
    return None


def guess_trans(year, engine, model, make="Ram"):
    if engine == "3.6phev":
        return "ecvt"
    tm = truck_model(make, model)
    if not tm:
        e = entry(make, model, year)
        rules = e[5] if e and e[5] else [(L, "auto4")]
        for until, key in rules:
            if not year or year <= until:
                return key
        return rules[-1][1]
    gen = generation(year, tm)
    if gen == 2:
        return "auto4"
    if gen == 3:
        if engine in ("5.9", "8.0", "8.3", "5.9cr"):
            return "auto4"
        return "rfe"
    if gen == 4:
        if tm in HD or engine in ("3.7", "4.7"):
            return "rfe"
        if year and year >= 2013 and engine in ("3.6", "5.7", "3.0"):
            return "8speed"
        return "rfe"
    if tm in HD and engine == "6.7":
        return "rfe"
    return "8speed"


def guess_model(engine, year=None):
    """Ram pickup model from its engine (the VIN doesn't say 1500 vs 2500 directly)."""
    if engine in ("6.4", "6.7", "5.9cr", "5.9cum12", "5.9cum24"):
        return "2500"
    if engine == "8.0" and year and year >= 2003:
        return "2500"
    return "1500"


def decode_vin(vin):
    info = {"vin": vin}
    if not vin or len(vin) != 17:
        return info
    info["year"] = vin_year(vin)
    info["make"] = vin_make(vin, info["year"])
    info["engine_code"] = vin[7].upper()
    return info


def obd_status(year, model, engine, make="Ram"):
    """(level, text) - can generic OBD-II talk to this vehicle? level 0 ok, 1 maybe, 2 no."""
    tm = truck_model(make, model)
    if year and year <= 1995:
        if tm or year == 1994 or engine == "8.0vip":
            return 2, ("1994-1995 models are OBD-I: there's no OBD-II port, so an adapter can't connect. "
                       "Use 'Look up a code' on the Trouble Codes page with the key on-off trick.")
        return 1, ("Most 1995 models are OBD-I and can't connect; a few have early OBD-II. If yours has a 16-pin "
                   "port under the dash, try Auto Connect. Otherwise use 'Look up a code' with the key on-off trick.")
    if engine == "5.9cum12":
        return 2, ("The 12-valve Cummins has a mechanical injection pump and no engine computer, so there's "
                   "no engine data to read. Gauges, a pyrometer and a boost gauge are the way to monitor it.")
    if tm:
        gen = generation(year, tm)
        if gen == 2 and tm in HD and engine in ("5.9", "8.0"):
            return 1, ("Many 1996-2002 2500/3500 trucks over 8,500 lb GVWR weren't OBD-II emissions-certified and "
                       "may not answer generic scanners. If yours connects, everything works normally.")
        if engine == "5.9cum24":
            return 1, ("The 24-valve Cummins engine computer isn't a full OBD-II system. Expect only a few basic "
                       "readings and codes. Detailed engine data needs a Chrysler DRB III-type tool.")
        if gen == 2:
            return 0, "1996-2002 trucks use OBD-II over J1850 VPW. This app supports it."
        if gen == 3:
            return 0, "3rd-gen trucks use J1850 VPW (earlier) or CAN (later). This app supports both."
    if engine in ("2.0phev", "1.3phev", "3.6phev"):
        return 1, ("Plug-in hybrid: engine data and codes read normally. Battery and electric-drive data aren't "
                   "part of generic OBD-II.")
    if year and year >= 2018:
        return 1, ("Many 2018 and newer vehicles have a Secure Gateway: reading works normally, but it blocks "
                   "clearing codes from generic adapters.")
    return 0, ""


class Vehicle:
    """What the app believes about the connected vehicle (user-overridable)."""

    def __init__(self):
        self.vin = None
        self.make = "Ram"
        self.year = 2015
        self.model = "1500"
        self.engine = "3.6"
        self.trans = "8speed"
        self.ecu_says_diesel = None
        self.connected = False
        self.notes = []
        self._vin_notes = []

    @property
    def engine_label(self):
        return ENGINES[self.engine][0]

    @property
    def kind(self):
        return ENGINES[self.engine][1]

    @property
    def family(self):
        return ENGINES[self.engine][2]

    @property
    def boosted(self):
        return ENGINES[self.engine][4]

    @property
    def truck(self):
        """'1500' / '2500' / '3500' / '1500 Classic' for a Ram pickup, else None."""
        return truck_model(self.make, self.model)

    @property
    def body(self):
        e = entry(self.make, self.model, self.year)
        return e[3] if e else "car"

    @property
    def gen(self):
        """Ram pickup generation (2-5), or None for other models."""
        return generation(self.year, self.truck) if self.truck else None

    @property
    def classic(self):
        """True for 1994-2002-era vehicles (different maintenance and service advice)."""
        if self.truck:
            return self.gen == 2
        return bool(self.year and self.year <= 2001)

    @property
    def title(self):
        y = self.year or 2015
        if self.truck:
            make = "Dodge Ram" if y <= 2010 else "Ram"
            return f"{self.year or ''} {make} {self.truck} {self.engine_label}".strip()
        make = "Dodge" if (self.make == "Ram" and self.model == "Dakota" and y <= 2010) else self.make
        return f"{self.year or ''} {make} {self.model} {self.engine_label}".strip()

    def fix_choices(self):
        """Keep model and engine valid for the chosen make and year. Returns True if anything changed."""
        changed = False
        models = models_for(self.make, self.year) or models_for(self.make)
        if self.model not in models:
            if self.make == "Dodge" and self.model in DODGE_RAM:
                self.make, self.model = "Ram", DODGE_RAM[self.model]  # Ram pickups moved to the Ram brand
            else:
                self.model = models[0]
            changed = True
        engines = engines_for(self.make, self.model, self.year)
        if self.engine not in engines:
            self.engine = engines[0]
            changed = True
        return changed

    def apply_vin(self, vin):
        self.vin = vin
        info = decode_vin(vin)
        self._vin_notes = []
        if info.get("year"):
            self.year = info["year"]
        make = info.get("make")
        code = info.get("engine_code")
        if make == "Ram" and not (vin[:3].upper() == "3C6" and vin[3:4].upper() == "T") and not vin.upper().startswith("ZFB"):
            # A Ram pickup. The 2019-2024 Ram 1500 Classic kept the older 'RR' VIN body code; the new 1500 uses 'SR'.
            classic = bool(self.year and 2019 <= self.year <= 2024 and vin[3:5].upper() == "RR")
            eng = VIN_ENGINE.get(4 if classic else generation(self.year, "1500"), {}).get(code)
            if eng:
                self.engine = eng
            elif vin:
                self._vin_notes.append(f"Engine code '{code}' in the VIN isn't in my list. Pick the engine in the Vehicle card.")
            if self.year and self.year <= 2010 and self.model in ("Dakota", "Ram Van") and self.make == "Dodge":
                pass  # keep the user's Dakota / Ram Van choice
            elif self.year and self.year <= 2010:
                self.make, self.model = "Dodge", "Ram " + guess_model(self.engine, self.year)
            else:
                self.make, self.model = "Ram", "1500 Classic" if classic else guess_model(self.engine, self.year)
            self.fix_choices()
        else:
            if make == "Ram":
                self.make, self.model = "Ram", "ProMaster City" if vin.upper().startswith("ZFB") else "ProMaster"
            elif make:
                model = vin_model(vin, make, self.year)
                if model:
                    self.make, self.model = make, model
                elif make != self.make:
                    self.make = make
                    self._vin_notes.append(f"The VIN says this is a {make}. Pick the model in the Vehicle card.")
            self.fix_choices()
            eng = VIN_ENGINE_2011.get(code) if self.year and self.year >= 2011 else None
            if eng and eng in engines_for(self.make, self.model, self.year):
                self.engine = eng
            elif make:
                self._vin_notes.append("Check the model and engine in the Vehicle card.")
        self.trans = guess_trans(self.year, self.engine, self.model, self.make)
        if vin and not make:
            self._vin_notes.append("This VIN doesn't look like a Dodge, Ram, Chrysler or Jeep. Generic OBD-II still works.")
        self.check_consistency()

    def check_consistency(self):
        self.notes = list(self._vin_notes)
        if self.connected and not self.vin:
            self.notes.append("Your vehicle didn't report its VIN (normal for most models before about 2005). "
                              "Set the make, year, model and engine here so the advice matches.")
        lvl, text = obd_status(self.year, self.model, self.engine, self.make)
        if lvl:
            self.notes.append(text)
        e = entry(self.make, self.model, self.year)
        if e and self.year and not e[1] <= self.year <= e[2]:
            self.notes.append(f"The {self.make} {self.model} wasn't sold as a {self.year} model "
                              f"(sold {e[1]}-{min(e[2], LATEST_YEAR)}). Please check the year and model.")
        elif e and self.year and self.engine not in engines_for(self.make, self.model, self.year):
            self.notes.append(f"The {self.engine_label} wasn't offered in the {self.year} {self.model}. "
                              "Please check the engine.")
        if self.ecu_says_diesel is not None and self.ecu_says_diesel != (self.kind == "diesel"):
            self.notes.append("Engine computer reports a " + ("diesel" if self.ecu_says_diesel else "gas") +
                              " engine, which doesn't match the selected engine. Please check the Vehicle card.")


# --------------------------------------------------------------------------------------
# Connected services / privacy by year (general information only)
# --------------------------------------------------------------------------------------
def telematics_status(year, model=None):
    """Returns (level, headline, explanation). level: 0 none, 1 limited, 2 may be available."""
    if not year:
        return 1, "Unknown year", "Connect to the vehicle or set the year in the Vehicle card."
    if year <= 2008:
        return (0, "No factory connected services",
                "Vehicles from this era had no factory cellular connection or connected services. Anything that "
                "connects to the internet would be an aftermarket product, like a remote-start app or an "
                "insurance plug-in device.")
    if year <= 2012:
        return (0, "No factory connected-services modem expected",
                "Vehicles from this era generally don't include a factory cellular connected-services modem. "
                "Hands-free calling uses your phone over Bluetooth. Check your window sticker or owner's manual to confirm.")
    if year <= 2017:
        return (1, "Connected services: check your vehicle",
                "Some vehicles from these years were offered with Uconnect Access connected services. Equipped vehicles "
                "usually have SOS / ASSIST buttons on the rear-view mirror or overhead console. Service availability has "
                "changed over the years as cellular networks were updated. Check with Uconnect customer care to see "
                "what's active on your VIN.")
    return (2, "Connected services may be available",
            "Many vehicles from this year on were offered with connected services (for example, a Uconnect radio with "
            "SOS / ASSIST features). Check with Uconnect customer care to see what's active on your VIN and to manage "
            "your preferences.")


_STEPS_DISABLE_MODERN = [
    ("Manage connected services through official channels",
     "Contact Uconnect customer care or use the manufacturer's official privacy page to review, change or cancel "
     "connected services for your VIN, and to set your data-sharing preferences. This is the supported way to "
     "manage these features without affecting your vehicle's safety systems."),
    ("Review app and account connections",
     "If you use a manufacturer app or online account, review which vehicles are linked and remove any you no "
     "longer own or use."),
    ("Clear personal data before selling or servicing",
     "Delete paired phones, contacts, call history and saved destinations, and reset HomeLink garage codes. "
     "Then use the radio's own 'Restore settings / Reset' option in its settings menu."),
]

_STEPS_DISABLE_OLD = [
    ("Know what's added to your vehicle",
     "If you've added aftermarket products with an app, like remote start or an insurance plug-in device, "
     "review each product's privacy settings and account through the company that provides it."),
    ("Clear personal data before selling",
     "If your radio has Bluetooth (factory or aftermarket), delete paired phones and contacts using its "
     "own settings menu."),
]

_STEPS_VIEW_MODERN = [
    ("Ask the manufacturer what's on file",
     "Depending on where you live, privacy laws may give you the right to ask a company what personal data it "
     "holds about you and to request deletion. Use the manufacturer's official privacy page or contact them to "
     "make a request."),
    ("Check consumer reports used by insurers",
     "In the US you can ask the consumer reporting agencies that insurers use for a free copy of your consumer "
     "disclosure report, and dispute anything inaccurate."),
    ("Ask your insurer",
     "If you've ever joined a usage-based insurance program (plug-in device or phone app), you can ask your "
     "insurer what data they hold and how it's used."),
    ("Data stored in the vehicle",
     "The radio stores phone contacts, call logs and saved destinations. Generic OBD-II, which this app uses, "
     "can't read any of that, and this app never sends data anywhere."),
]

_STEPS_VIEW_OLD = [
    ("Ask your insurer",
     "If you've ever joined a usage-based insurance program (plug-in device or phone app), you can ask your "
     "insurer what data they hold and how it's used."),
    ("Check consumer reports used by insurers",
     "In the US you can ask the consumer reporting agencies that insurers use for a free copy of your consumer "
     "disclosure report, and dispute anything inaccurate."),
    ("Data stored in the vehicle",
     "The engine computer keeps trouble codes and freeze-frame data only. Generic OBD-II, which this app uses, "
     "can read those, and this app never sends data anywhere."),
]


def privacy_steps(year):
    """(steps to manage connected services, steps to see your data) for this year."""
    if year and year <= 2008:
        return _STEPS_DISABLE_OLD, _STEPS_VIEW_OLD
    return _STEPS_DISABLE_MODERN, _STEPS_VIEW_MODERN
