"""Package Histeclipse's ocean maps, relief, close-up ground, gas flares, wells, mined land, mines' outlines, dams, night lights, fertiliser, built-up land, groundwater, land water, ocean acidity, haze, the ozone layer, forest loss, farmland, heat and work and simulated impact or verify published releases offline."""

import argparse
import calendar
import csv
import hashlib
import json
import math
import re
import struct
import zlib
from collections import defaultdict
from decimal import Decimal
from itertools import accumulate
from pathlib import Path

SITE = Path("docs")
WARNING = 550_000_000
BUDGET = 750_000_000
SERIES = {
    "enso-ersst": ("huang2025ersst6", "1854-01", (181, 91)),
    "enso-sst": ("huang2021oisst", "1981-09", (361, 181)),
}


GROUND_CREDIT = ("NASA Blue Marble Next Generation, April 2004, with topography and bathymetry,"
                 " NASA Earth Observatory (Reto Stöckli)")
GROUND_CHANGES = ("Halved from 500 m to about 0.93 km a pixel at the equator, cut into tiles of 675 pixels"
                  " and packed as WebP at quality 85")
FLARE_YEARS = 14
IMPACT_BYTES = 8_000_000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def months(first, last):
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", last) or last < first:
        raise ValueError("Invalid end month")
    while first <= last:
        yield first
        year, month = map(int, first.split("-"))
        first = f"{year + (month == 12):04}-{month % 12 + 1:02}"


def validate_image(raw, size):
    if not 24 <= len(raw) <= 65536 or raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG or size")
    if raw[12:16] != b"IHDR" or struct.unpack(">II", raw[16:24]) != size:
        raise ValueError("Unexpected grid")


def put(path, data, build):
    if build and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
    elif path.read_bytes() != data:
        raise ValueError(f"Content mismatch at {path}")


def validate_webp(raw, size, what):
    """A lossless WebP of the size given, small enough for the viewer to read."""
    if (not 25 <= len(raw) <= 1048576 or raw[:4] != b"RIFF" or
            int.from_bytes(raw[4:8], "little") != len(raw) - 8 or
            raw[8:16] != b"WEBPVP8L" or raw[20] != 47):
        raise ValueError("Expected lossless WebP")
    held = int.from_bytes(raw[21:25], "little")
    if ((held & 16383) + 1, ((held >> 14) & 16383) + 1) != size:
        raise ValueError(f"Unexpected {what} dimensions")


def validate_relief(raw):
    """A 675-cell core and two neighbours on each side."""
    validate_webp(raw, (679, 679), "relief")


def relief(root, folder, source, dataset):
    """Publish only the sparse 1-minute level. The grid also describes the local parents."""
    grid = (source / "manifest.json" if source else folder / "relief-grid.json").read_bytes()
    info = json.loads(grid)
    level = info["levels"][-1]
    if (info["tileSize"] != 675 or info["border"] != 2 or info["offset"] != 11000 or
            info["water"] != dict(ocean=255, lake=128, land=0) or
            (level["z"], level["columns"], level["rows"]) != (4, 32, 16) or
            info["path"] != "{z}/{x}/{y}.webp" or "ETOPO 2022" not in info["credit"] or
            "Natural Earth" not in info["credit"]):
        raise ValueError("Unexpected relief grid")
    dataset("relief-grid", grid)
    cells = {(x, y) for x in range(32) for y in range(16)}
    missing = set(level["missing"])
    if len(missing) != len(level["missing"]) or not missing <= {f"{x}/{y}" for x, y in cells}:
        raise ValueError("Invalid sparse coordinates")
    keys = sorted((x, y) for x, y in cells if f"{x}/{y}" not in missing)
    if not keys:
        raise ValueError("Empty relief level")
    if source:
        paths = {source / f"4/{x}/{y}.webp" for x, y in keys}
        if paths != set((source / "4").rglob("*.webp")):
            raise ValueError("Missing or extra relief tile")
    else:
        stored = json.loads((folder / "relief-4.json").read_bytes())["tiles"]
        if len(stored) != len(keys):
            raise ValueError("Wrong relief tile count")
    objects = set()
    rows = []
    for i, (x, y) in enumerate(keys):
        if source:
            raw = (source / f"4/{x}/{y}.webp").read_bytes()
            sha = digest(raw)
        else:
            sha = stored[i][3]
            if not re.fullmatch("[0-9a-f]{64}", sha):
                raise ValueError("Invalid tile digest")
            raw = (root / "objects" / f"{sha}.webp").read_bytes()
            if digest(raw) != sha:
                raise ValueError(f"Corrupt relief tile {x}/{y}")
        validate_relief(raw)
        path = root / "objects" / f"{sha}.webp"
        if source:
            put(path, raw, True)
        objects.add(path)
        rows.append([x, y, len(raw), sha])
    dataset("relief-4", encode(dict(schemaVersion=1, sources=["etopo2022", "naturalEarth"],
                                    level=4, tiles=rows)))
    return objects


def flares(raw):
    """Gas flares at oil and gas fields: one file, published byte for byte."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["zhizhin2026Flares"] or
            info["licence"] != "CC BY-NC 4.0" or "10.5281/zenodo.23091822" not in info["credit"] or
            not info["changes"] or info["units"] != "million cubic metres of gas a year" or
            info["last"] - info["first"] + 1 != FLARE_YEARS):
        raise ValueError("Unexpected flare metadata")
    if any(len(info[key]) != FLARE_YEARS for key in ("world", "share")) or not info["countries"]:
        raise ValueError("Unexpected flare totals")
    rows = info["flares"]
    if not rows or any(len(row) != 3 + FLARE_YEARS or abs(row[0]) > 90 or abs(row[1]) > 180 or
                       row[2] not in range(len(info["kinds"])) or
                       any(gas is not None and gas < 0 for gas in row[3:]) for row in rows):
        raise ValueError("Unexpected flare")


def count(value):
    return type(value) is int and value >= 0


def wells(raw):
    """Oil and gas wells by cell and decade: one file, published byte for byte."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or
            info["sources"] != ["obrien2026Ogim", "omara2023Ogim", "eiaInternational", "naturalEarth"] or
            info["licence"] != "CC BY 4.0" or "10.5281/zenodo.24505991" not in info["credit"] or
            not info["changes"] or info["units"] != "wells"):
        raise ValueError("Unexpected well metadata")
    decades = info["decades"]
    if decades != list(range(1850, 2030, 10)) or info["last"] // 10 * 10 != decades[-1]:
        raise ValueError("Unexpected decades")
    rows = info["cells"]
    if not rows or any(len(row) < 3 or len(row) == 4 or abs(row[0]) > 90 or abs(row[1]) > 180 or
                       not all(map(count, row[2:])) or sum(row[2:3] + row[4:]) == 0 or
                       (len(row) > 4 and row[3] + len(row) - 4 > len(decades)) for row in rows):
        raise ValueError("Unexpected cell")
    listed = info["countries"]
    if (sum(each["wells"] for each in listed) != sum(sum(row[2:3] + row[4:]) for row in rows) or
            sum(each["undated"] for each in listed) != sum(row[2] for row in rows)):
        raise ValueError("Countries and cells disagree")


def dams(raw):
    """The world's dams, the largest first: one file, published byte for byte.

    Those with a building year, those known to stand by one, and those with neither stay apart."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["globalDamWatch", "gan2024Kakhovka"] or
            info["licence"] != "CC BY 4.0" or "10.6084/m9.figshare.25988293" not in info["credit"] or
            not info["changes"] or not info["note"] or
            info["units"] != {"water": "million cubic metres of room, at most, behind the dam"}):
        raise ValueError("Unexpected dam metadata")
    for key, columns, years in (("dated", 4, (1, 2023)), ("standingBy", 4, (1984, 2023)), ("undated", 3, None)):
        rows = info[key]
        if not rows or any(len(row) != columns or abs(row[0]) > 90 or abs(row[1]) > 180 or
                           not (row[-1] is None or row[-1] > 0) or
                           (years and not (count(row[2]) and years[0] <= row[2] <= years[1])) for row in rows):
            raise ValueError("Unexpected dam")
        room = [row[-1] or 0 for row in rows]
        if room != sorted(room, reverse=True):
            raise ValueError("Dams out of order")
    dated = info["dated"]
    gone, named = info["gone"], [each["dam"] for each in info["named"]]
    if (any(not 0 <= place < len(dated) or year < dated[place][2] for place, year in gone) or
            named != sorted(set(named)) or not 0 <= named[0] <= named[-1] < len(dated) or
            any(not each["name"] or not each["countries"] for each in info["named"])):
        raise ValueError("Unexpected name or end")


def night_lights(root, raw, source):
    """The lights at night: a list, published byte for byte, and a lossless WebP for each year.

    Each year's row has its picture's size and SHA-256, and how far north its lights reach."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["harmonizedNightLights"] or
            info["licence"] != "CC BY 4.0" or "10.6084/m9.figshare.9828827" not in info["credit"] or
            not info["changes"] or not info["units"] or
            (info["north"], info["south"], info["columns"], info["rows"]) != (75, -65, 3600, 1400)):
        raise ValueError("Unexpected night light metadata")
    rows = info["years"]
    if (not rows or [row[0] for row in rows] != list(range(1992, 1992 + len(rows))) or
            not 1992 <= info["olderTo"] < rows[-1][0] or
            any(len(row) != 4 or not count(row[1]) or not re.fullmatch("[0-9a-f]{64}", row[2]) or
                not 50 < row[3] <= info["north"] for row in rows)):
        raise ValueError("Unexpected year of night lights")
    if source and {p.name for p in source.glob("*.webp")} != {f"{row[0]}.webp" for row in rows}:
        raise ValueError("Missing or extra year of night lights")
    return yearly(root, source, rows, (info["columns"], info["rows"]), "night lights")


def validate_photo(raw):
    """A lossy WebP of 675 pixels a side, as the viewer's pipeline cuts the Blue Marble."""
    if (not 30 <= len(raw) <= 1048576 or raw[:4] != b"RIFF" or
            int.from_bytes(raw[4:8], "little") != len(raw) - 8 or
            raw[8:16] != b"WEBPVP8 " or raw[23:26] != b"\x9d\x01\x2a"):
        raise ValueError("Expected a lossy WebP of the ground")
    size = tuple(int.from_bytes(raw[at:at + 2], "little") & 16383 for at in (26, 28))
    if size != (675, 675):
        raise ValueError("Unexpected ground dimensions")


def ground(root, folder, source, dataset):
    """Publish the Blue Marble's sharpest level: a list for each of NASA's eight tiles."""
    grid = (source / "manifest.json" if source else folder / "ground-grid.json").read_bytes()
    info = json.loads(grid)
    level = info["levels"][-1]
    parts = [f"{column}{row}" for row in "12" for column in "ABCD"]
    if (info["tileSize"] != 675 or info["path"] != "{z}/{x}/{y}.webp" or
            (level["z"], level["columns"], level["rows"]) != (5, 64, 32) or
            [re.search(r"world\.topo\.bathy\.200404\.3x21600x21600\.(\w\d)\.jpg$", each["url"])[1]
             for each in level["sources"]] != parts):
        raise ValueError("Unexpected ground grid")
    dataset("ground-grid", grid)
    cells = {(x, y) for x in range(64) for y in range(32)}
    if source and {source / f"5/{x}/{y}.webp" for x, y in cells} != set((source / "5").rglob("*.webp")):
        raise ValueError("Missing or extra ground tile")
    objects = set()
    for part in parts:
        name = f"ground-{part.lower()}"
        west, north = "ABCD".index(part[0]) * 16, (int(part[1]) - 1) * 16
        keys = [(x, y) for x in range(west, west + 16) for y in range(north, north + 16)]
        if not source:
            stored = json.loads((folder / f"{name}.json").read_bytes())["tiles"]
            if [tuple(row[:2]) for row in stored] != keys:
                raise ValueError("Wrong ground tiles")
        rows = []
        for i, (x, y) in enumerate(keys):
            if source:
                raw = (source / f"5/{x}/{y}.webp").read_bytes()
                sha = digest(raw)
            else:
                sha = stored[i][3]
                if not re.fullmatch("[0-9a-f]{64}", sha):
                    raise ValueError("Invalid tile digest")
                raw = (root / "objects" / f"{sha}.webp").read_bytes()
                if digest(raw) != sha:
                    raise ValueError(f"Corrupt ground tile {x}/{y}")
            validate_photo(raw)
            path = root / "objects" / f"{sha}.webp"
            if source:
                put(path, raw, True)
            objects.add(path)
            rows.append([x, y, len(raw), sha])
        dataset(name, encode(dict(
            schemaVersion=1, sources=["blueMarble"], credit=GROUND_CREDIT, licence="Public domain",
            changes=GROUND_CHANGES, level=5, tiles=rows)))
    return objects


def yearly(root, source, rows, size, what):
    """A lossless WebP for each row of year, bytes and SHA-256, stored once in the shared objects."""
    objects = set()
    for year, length, sha, *_ in rows:
        path = root / "objects" / f"{sha}.webp"
        image = (source / f"{year}.webp" if source else path).read_bytes()
        if len(image) != length or digest(image) != sha:
            raise ValueError(f"Corrupt {what} for {year}")
        validate_webp(image, size, what)
        if source:
            put(path, image, True)
        objects.add(path)
    return objects


def fertiliser(root, raw, source):
    """Nitrogen and phosphorus on cropland: a list, and a lossless WebP for each and each year."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["luTianFertiliser"] or
            info["licence"] != "CC BY 3.0" or "10.1594/PANGAEA.863323" not in info["credit"] or
            not info["changes"] or not info["units"] or
            (info["north"], info["south"], info["columns"], info["rows"]) != (84, -56, 720, 280) or
            list(info["nutrients"]) != ["nitrogen", "phosphorus"]):
        raise ValueError("Unexpected fertiliser metadata")
    objects = set()
    for name, nutrient in info["nutrients"].items():
        rows = nutrient["years"]
        # The source's years before 1961 repeat that year's map made smaller: they are no record.
        if ([row[0] for row in rows] != list(range(1961, 2014)) or not count(nutrient["most"]) or
                any(len(row) != 3 or not count(row[1]) or not re.fullmatch("[0-9a-f]{64}", row[2])
                    for row in rows)):
            raise ValueError(f"Unexpected year of {name}")
        if source and {p.name for p in (source / name).glob("*.webp")} != {f"{row[0]}.webp" for row in rows}:
            raise ValueError(f"Missing or extra year of {name}")
        objects |= yearly(root, source and source / name, rows, (info["columns"], info["rows"]), name)
    return objects


def built_up(root, raw, source):
    """The ground built or paved over: a list, and a lossless WebP by every fifth year from 1985."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["gisd30"] or
            info["licence"] != "CC BY 4.0" or "10.5281/zenodo.5220816" not in info["credit"] or
            not info["changes"] or not info["units"] or
            (info["north"], info["south"], info["columns"], info["rows"]) != (85, -60, 3600, 1450)):
        raise ValueError("Unexpected built-up land metadata")
    rows = info["years"]
    if ([row[0] for row in rows] != list(range(1985, 2025, 5)) or
            any(len(row) != 3 or not count(row[1]) or not re.fullmatch("[0-9a-f]{64}", row[2]) for row in rows)):
        raise ValueError("Unexpected year of built-up land")
    if source and {p.name for p in source.glob("*.webp")} != {f"{row[0]}.webp" for row in rows}:
        raise ValueError("Missing or extra year of built-up land")
    return yearly(root, source, rows, (info["columns"], info["rows"]), "built-up land")


def land_water(root, raw, source):
    """The land's water: a list, and a lossless WebP for each year the satellites flew long enough."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["costgTws"] or
            info["licence"] != "CC BY 4.0" or "10.5880/COST-G.GRAVIS_02_L3_TWS" not in info["credit"] or
            not info["changes"] or not info["units"] or
            (info["north"], info["south"], info["columns"], info["rows"]) != (90, -90, 360, 180) or
            info["scale"] != [-200, 100]):
        raise ValueError("Unexpected land water metadata")
    rows = info["years"]
    # No satellite flew from July 2017 to May 2018, so neither year has enough months.
    held = [year for year in range(2003, rows[-1][0] + 1) if year not in (2017, 2018)] if rows else []
    if (not rows or [row[0] for row in rows] != held or
            any(len(row) != 3 or not count(row[1]) or not re.fullmatch("[0-9a-f]{64}", row[2])
                for row in rows)):
        raise ValueError("Unexpected year of land water")
    if source and {p.name for p in source.glob("*.webp")} != {f"{row[0]}.webp" for row in rows}:
        raise ValueError("Missing or extra year of land water")
    return yearly(root, source, rows, (info["columns"], info["rows"]), "land water")


def haze(root, raw, source):
    """Haze, smoke and dust in the air: a list, and a lossless WebP for each year from 2003."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["camsEac4Monthly"] or
            info["licence"] != "CC BY 4.0" or "10.24381/fd75fff2" not in info["credit"] or
            # Copernicus asks for both of these wherever its data is changed and passed on.
            "Contains modified Copernicus" not in info["credit"] or
            "neither the European Commission nor ECMWF is responsible" not in info["credit"] or
            not info["changes"] or not info["units"] or
            (info["north"], info["south"], info["columns"], info["rows"]) != (90, -90, 360, 180) or
            info["scale"] != [0, 2]):
        raise ValueError("Unexpected haze metadata")
    rows = info["years"]
    if (not rows or [row[0] for row in rows] != list(range(2003, 2003 + len(rows))) or
            any(len(row) != 3 or not count(row[1]) or not re.fullmatch("[0-9a-f]{64}", row[2])
                for row in rows)):
        raise ValueError("Unexpected year of haze")
    if source and {p.name for p in source.glob("*.webp")} != {f"{row[0]}.webp" for row in rows}:
        raise ValueError("Missing or extra year of haze")
    return yearly(root, source, rows, (info["columns"], info["rows"]), "haze")


def ozone(root, raw, source):
    """The ozone layer day by day: a list, and a lossless WebP for each half of each season."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["camsEac4"] or
            info["licence"] != "CC BY 4.0" or
            # The data and the paper its makers ask for.
            any(doi not in info["credit"] for doi in
                ("10.24381/d58bbf47", "10.5194/acp-19-3515-2019")) or
            # Copernicus asks for both of these wherever its data is changed and passed on.
            "Contains modified Copernicus" not in info["credit"] or
            "neither the European Commission nor ECMWF is responsible" not in info["credit"] or
            not info["changes"] or info["units"] != {"R": "km", "G": "km", "B": "Dobson units"}):
        raise ValueError("Unexpected ozone metadata")
    # How to read a picture: one kind of image, its days stacked one under the other.
    [kind] = info["raster"]["images"]
    grid = kind["grid"]
    if ((kind["files"], kind["of"], kind["stack"]) !=
            ("../objects/<sha256>.webp", "pictures", "days") or
            (grid["rows"], grid["columns"], grid["north"], grid["west"], grid["step"]) !=
            (61, 120, 90, 0, 3)):
        raise ValueError("Unexpected ozone grid")
    listed = info["pictures"]
    # Each season runs from 1 July to 31 December: 92 days, then 92 more.
    firsts = [f"{year}-{month}-01" for year in range(2003, 2003 + len(listed) // 2)
              for month in ("07", "10")]
    if (not listed or [each["first"] for each in listed] != firsts or
            any(set(each) != {"first", "days", "bytes", "sha256"} or each["days"] != 92 or
                not count(each["bytes"]) or not re.fullmatch("[0-9a-f]{64}", each["sha256"])
                for each in listed)):
        raise ValueError("Unexpected picture of ozone")
    if source and {p.name for p in source.glob("*.webp")} != {f"{each}.webp" for each in firsts}:
        raise ValueError("Missing or extra picture of ozone")
    rows = [(each["first"], each["bytes"], each["sha256"]) for each in listed]
    return yearly(root, source, rows, (120, 61 * 92), "ozone")


def forest_loss(root, raw, source):
    """Forest lost: a list, published byte for byte, and a lossless WebP for each year from 2001."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or
            info["sources"] != ["globalForestChange", "forestExtentGrid", "forestLossDrivers"] or
            info["licence"] != "CC BY 4.0" or
            # The credit the makers of the maps ask for wherever they are shown.
            "Hansen/UMD/Google/USGS/NASA" not in info["credit"] or
            any(doi not in info["credit"] for doi in
                ("10.1126/science.1244693", "10.5281/zenodo.21921989", "10.5281/zenodo.19485190")) or
            not info["changes"] or not info["units"] or
            (info["north"], info["south"], info["columns"], info["rows"]) != (90, -90, 1440, 720)):
        raise ValueError("Unexpected forest loss metadata")
    rows = info["years"]
    if (not rows or [row[0] for row in rows] != list(range(2001, 2001 + len(rows))) or
            any(len(row) != 3 or not count(row[1]) or not re.fullmatch("[0-9a-f]{64}", row[2])
                for row in rows)):
        raise ValueError("Unexpected year of forest loss")
    if source and {p.name for p in source.glob("*.webp")} != {f"{row[0]}.webp" for row in rows}:
        raise ValueError("Missing or extra year of forest loss")
    return yearly(root, source, rows, (info["columns"], info["rows"]), "forest loss")


#: The years farmland is mapped, as astronomical years: 10,000 BCE is -9999. The viewer keeps 2023.
FARMED = [*range(-9999, 0, 1000), 1, *range(100, 1701, 100), *range(1710, 2021, 10)]


def farmland(root, raw, source):
    """Land cropped and grazed: a list, published byte for byte, and a lossless WebP a step."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["hyde33"] or
            info["licence"] != "CC BY 3.0" or
            # The database, the paper its makers ask for, and the copy it was read from.
            any(doi not in info["credit"] for doi in
                ("10.24416/UU01-94FNH0", "10.5194/essd-9-927-2017", "10.5281/zenodo.23208896")) or
            not info["changes"] or set(info["units"]) != {"red", "green"} or
            (info["north"], info["south"], info["columns"], info["rows"]) != (90, -90, 1440, 720)):
        raise ValueError("Unexpected farmland metadata")
    rows = info["years"]
    if ([row[0] for row in rows] != FARMED or
            any(len(row) != 3 or not count(row[1]) or not re.fullmatch("[0-9a-f]{64}", row[2])
                for row in rows)):
        raise ValueError("Unexpected year of farmland")
    if source and {p.name for p in source.glob("*.webp")} != {f"{row[0]}.webp" for row in rows}:
        raise ValueError("Missing or extra year of farmland")
    return yearly(root, source, rows, (info["columns"], info["rows"]), "farmland")


def ocean_acidity(root, raw, source):
    """The sea's acidity: a list, published byte for byte, and a lossless WebP for each year."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["oceanSodaEthz"] or
            info["licence"] != "CC0 1.0" or "10.25921/m5wx-ja34" not in info["credit"] or
            not info["changes"] or not info["units"] or
            (info["north"], info["south"], info["columns"], info["rows"]) != (90, -90, 360, 180) or
            info["scales"] != {"aragonite": [0, 5], "ph": [7.75, 8.35], "change": [-50, 50]}):
        raise ValueError("Unexpected ocean acidity metadata")
    rows = info["years"]
    # The source starts in February 1982, so 1983 is its first whole year.
    if (not rows or [row[0] for row in rows] != list(range(1983, 1983 + len(rows))) or
            any(len(row) != 3 or not count(row[1]) or not re.fullmatch("[0-9a-f]{64}", row[2])
                for row in rows)):
        raise ValueError("Unexpected year of ocean acidity")
    if source and {p.name for p in source.glob("*.webp")} != {f"{row[0]}.webp" for row in rows}:
        raise ValueError("Missing or extra year of ocean acidity")
    return yearly(root, source, rows, (info["columns"], info["rows"]), "ocean acidity")


def heat_work(root, raw, source):
    """The working hours heat takes: a list with the world's totals, and a lossless WebP a level."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["parsons2021Data", "parsons2021", "naturalEarth"] or
            info["licence"] != "CC BY 4.0" or "10.5281/zenodo.5594470" not in info["credit"] or
            not info["changes"] or not info["units"] or
            (info["north"], info["south"], info["columns"], info["rows"]) != (84, -56, 720, 280) or
            (info["hours"], info["most"], info["mostWon"]) != (4380, 1500, 360)):
        raise ValueError("Unexpected heat and work metadata")
    levels = info["levels"]
    rows = [level["picture"] for level in levels]
    # A warmer world loses more hours and more money, and wins a smaller share of them back.
    if ([level["warmer"] for level in levels] != [0, 1, 2, 3] or
            any(len(row) != 3 or row[0] != level["warmer"] or not count(row[1]) or
                not re.fullmatch("[0-9a-f]{64}", row[2]) for row, level in zip(rows, levels)) or
            any(not count(level[name]) for level in levels for name in ("lost", "wonBack", "money")) or
            any(a["lost"] >= b["lost"] or a["money"] >= b["money"] or a["wonBack"] <= b["wonBack"]
                for a, b in zip(levels, levels[1:]))):
        raise ValueError("Unexpected level of heat and work")
    if source and {p.name for p in source.glob("*.webp")} != {f"{row[0]}.webp" for row in rows}:
        raise ValueError("Missing or extra level of heat and work")
    return yearly(root, source, rows, (info["columns"], info["rows"]), "heat and work")


def groundwater(raw):
    """Aquifers and their trend, and the change by the square degree: one file, byte for byte."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or info["sources"] != ["jasechko2024Data", "jasechko2024"] or
            info["licence"] != "CC BY 4.0" or "10.5281/zenodo.10003697" not in info["credit"] or
            not info["changes"] or list(info["units"]) != ["trend", "years", "outline"] or
            (info["first"], info["last"], info["against"]) != (1950, 2022, 2000)):
        raise ValueError("Unexpected groundwater metadata")
    names = [name for name, *_ in info["aquifers"]]
    if len(names) != 1693 or len(set(names)) != len(names) or not all(names):
        raise ValueError("Unexpected aquifers")
    for name, slope, wells, rings in info["aquifers"]:
        if abs(slope) > 3 or not count(wells) or not rings:
            raise ValueError(f"Unexpected trend of {name}")
        for ring in rings:
            # A ring is its first corner, then the steps on: a triangle has two of them.
            if len(ring) < 6 or len(ring) % 2 or any(type(part) is not int for part in ring):
                raise ValueError(f"Unexpected outline of {name}")
            if any(not -9000 <= lat <= 9000 for lat in accumulate(ring[::2])) or any(
                    not -18000 <= lon <= 18000 for lon in accumulate(ring[1::2])):
                raise ValueError(f"Outline of {name} off the map")
    squares = info["squares"]
    corners = [tuple(row[:2]) for row in squares]
    if not squares or corners != sorted(set(corners)):
        raise ValueError("Squares out of order")
    years = info["last"] - info["first"] + 1
    for south, west, wells, change in squares:
        if not (-90 <= south < 90 and -180 <= west < 180 and count(wells) and len(change) == years):
            raise ValueError("Unexpected square")
        # Against 2000, so that year is nothing; a year without enough wells is null.
        if change[info["against"] - info["first"]] != 0 or any(
                metres is not None and (type(metres) is not int or abs(metres) > 1000) for metres in change):
            raise ValueError("Unexpected change")


def mines(raw):
    """Land cleared for mines by cell, every five years: one file, published byte for byte.

    Version 2 adds the land seen green again, a row for each cell in the same order."""
    info = json.loads(raw)
    if (info["schemaVersion"] not in (1, 2) or
            info["sources"] != ["xu2026MinedLand", "xu2026MinedLandPaper", "tangWerner2023",
                                "maus2022Polygons", "naturalEarth"] or
            info["licence"] != "CC BY-SA 4.0" or not info["changes"] or info["units"] != "hectares" or
            any(doi not in info["credit"] for doi in
                ("10.5281/zenodo.22922125", "10.5281/zenodo.6806817", "10.1594/PANGAEA.942325"))):
        raise ValueError("Unexpected mine metadata")
    steps = len(info["ends"])
    if info["first"] != 1985 or info["ends"] != [1990, 1995, 2000, 2005, 2010, 2015, 2020, 2022]:
        raise ValueError("Unexpected steps")
    rows = info["cells"]
    if not rows or any(len(row) < 3 or len(row) == 4 or abs(row[0]) > 90 or abs(row[1]) > 180 or
                       not all(map(count, row[2:])) or sum(row[2:3] + row[4:]) == 0 or
                       (len(row) > 4 and row[3] + len(row) - 4 > steps) for row in rows):
        raise ValueError("Unexpected cell")
    totals = info["cleared"], info["regrown"], *(each["cleared"] for each in info["countries"])
    if any(len(total) != steps or not all(map(count, total)) for total in totals):
        raise ValueError("Unexpected totals")
    # Every cell is rounded to a hectare on its own: up to half of one apart in each figure.
    figures = sum(len(row[2:3] + row[4:]) for row in rows)
    if (abs(sum(sum(row[2:3] + row[4:]) for row in rows) - info["undated"] - sum(info["cleared"])) >
            figures / 2 or any(sum(each["cleared"][i] for each in info["countries"]) > info["cleared"][i]
                               for i in range(steps))):
        raise ValueError("Totals and cells disagree")
    if info["schemaVersion"] == 1:
        return
    green = info["cellsRegrown"]
    if len(green) != len(rows) or any(
            row and (len(row) < 2 or not all(map(count, row)) or sum(row[1:]) == 0 or
                     row[0] + len(row) - 1 > steps) for row in green):
        raise ValueError("Unexpected regrown cell")
    figures = sum(len(row[1:]) for row in green)
    if abs(sum(sum(row[1:]) for row in green) - sum(info["regrown"])) > figures / 2 + steps:
        raise ValueError("Regrown totals and cells disagree")


def outline(square, raw):
    """The outlines of the large mines whose middles are in one square of 20 degrees.

    Version 2 adds the land seen green again in each, after the land cleared."""
    info = json.loads(raw)
    areas = {1: ("cleared",), 2: ("cleared", "regrown")}.get(info["schemaVersion"], ())
    if (not areas or
            info["sources"] != ["xu2026MinedLand", "xu2026MinedLandPaper", "tangWerner2023",
                                "maus2022Polygons"] or
            info["licence"] != "CC BY-SA 4.0" or not info["changes"] or
            info["units"] != {"undated": "hectares", **dict.fromkeys(areas, "hectares"),
                              "rings": "1/2000 degree"} or
            any(doi not in info["credit"] for doi in
                ("10.5281/zenodo.22922125", "10.5281/zenodo.6806817", "10.1594/PANGAEA.942325"))):
        raise ValueError("Unexpected outline metadata")
    if (info["square"] != square or info["perDegree"] != 2000 or info["first"] != 1985 or
            info["ends"] != [1990, 1995, 2000, 2005, 2010, 2015, 2020, 2022]):
        raise ValueError("Unexpected square or steps")
    south = int(square[1:3]) * (-1 if square[0] == "s" else 1)
    west = int(square[4:]) * (-1 if square[3] == "w" else 1)
    numbers = set()
    for number, undated, *by_step, rings in info["mines"]:
        if (not count(number) or not count(undated) or len(by_step) != len(areas) or
                any(len(area) != len(info["ends"]) or not all(map(count, area)) for area in by_step) or
                not rings):
            raise ValueError("Unexpected mine")
        numbers.add(number)
        for ring in rings:
            if len(ring) < 6 or len(ring) % 2 or any(type(step) is not int for step in ring):
                raise ValueError("Unexpected ring")
            # A mine is in the square its middle is in, and may reach over the edge.
            for steps, corner in ((ring[::2], south), (ring[1::2], west)):
                if any(not corner - 2 <= at / 2000 <= corner + 22 for at in accumulate(steps)):
                    raise ValueError("Ring outside its square")
    if not numbers or len(numbers) != len(info["mines"]):
        raise ValueError("Missing or repeated mine")


def impact(raw, folder):
    """The Moon-forming impact, simulated: its credit, and one packed run beside it."""
    info = json.loads(raw)
    if (info["schemaVersion"] != 1 or
            info["sources"] != ["moonImpactRun", "kegerreis2022", "reinhardt2017"] or
            info["licence"] != "Non-commercial use with credit" or
            "10.3847/2041-8213/ac8d96" not in info["credit"] or
            "10.1093/mnras/stx322" not in info["credit"] or
            not info["changes"] or not info["note"]):
        raise ValueError("Unexpected impact metadata")
    run = info["run"]
    if run["path"] != "canonical.bin" or not count(run["bytes"]) or run["bytes"] > IMPACT_BYTES:
        raise ValueError("Unexpected impact run")
    packed = (folder / run["path"]).read_bytes()
    if len(packed) != run["bytes"] or digest(packed) != run["sha256"]:
        raise ValueError("Content mismatch in the impact run")
    body = zlib.decompress(packed)
    size = struct.unpack("<I", body[:4])[0]
    head = json.loads(body[4:4 + size])
    drawn, times = head["count"], head["times"]
    # A kind for each particle, seven bytes for each at each moment, then where each orbit settles.
    settles = -(-(4 + size + drawn * (1 + 7 * len(times))) // 4) * 4
    if (len(body) != settles + 4 * drawn or drawn != info["drawn"] or drawn > info["particles"] or
            [times[0], times[-1]] != [info["first"], info["last"]] or
            any(a >= b for a, b in zip(times, times[1:])) or
            any(kind > 7 for kind in body[4 + size:4 + size + drawn])):
        raise ValueError("Unexpected impact run")
    return {run["path"]: packed}


def mekong(root, source, dataset):
    """A single lossless lookup for six heights. Pin the independently verified output."""
    sha = "cea233561846614f598ebaa41cf6f475569a25702f2be916e22b1ca3a43b2db2"
    path = root / "objects" / f"{sha}.png"
    raw = ((source / "classes.png") if source else path).read_bytes()
    if digest(raw) != sha:
        raise ValueError("Unexpected Mekong connectivity grid")
    put(path, raw, source is not None)
    dataset("mekong", encode(dict(
        schemaVersion=1, sources=["mekongDeltaDTM", "seeger2026", "copernicusWbm"],
        sha256=sha, bytes=len(raw), width=1800, height=1800,
        crs="EPSG:32648", origin=[582470.4266572336, 1061048.6455016858],
        cellMetres=30.352793553864597, pinLonLat=[106, 9.35], cm=[0, 20, 50, 100, 200, 500],
        classes=["unused", "ocean", "lake", "river", "unknown", "unreached",
                 "connected at zero", "buffer sensitive", "20 cm", "50 cm", "100 cm",
                 "200 cm", "500 cm"],
        method="First tested rise reaching land from the ocean via rivers or lower land "
               "sharing an edge. Lakes and gaps block flow. The two buffers are 320 and "
               "1152 cells. Static heights relative to 1993–July 2021 mean sea level.",
        credit="Seeger & Minderhoud (2026), DeltaDTM v1.1 referenced to mean sea level "
               "(MDT HYBRID-CNES-CLS2022) for the Mekong Delta, "
               "https://doi.org/10.5281/zenodo.18347786 and https://doi.org/10.1038/s41598-026-38315-y "
               "after Pronk (2024), https://doi.org/10.4121/21997565.V4. "
               "Cropped and classified. Elevation derivatives CC BY-NC-SA 4.0 "
               "https://creativecommons.org/licenses/by-nc-sa/4.0/",
        water="Water mask reprojected and classified, produced using Copernicus WorldDEM-30 "
              "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided "
              "under COPERNICUS by the European Union and ESA; all rights reserved. "
              "The organisations in charge of the Copernicus programme by law or by delegation "
              "do not incur any liability for any use of the Copernicus WorldDEM-30. "
              "Retain these notices and observe https://dataspace.copernicus.eu/sites/default/"
              "files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf#page=22",
    )))
    return {path}


def energy(folder, build, dataset):
    """Retain the pipeline's audit header and pin each reporting area for direct lookup."""
    audit = (folder / ("manifest.json" if build else "energy.json")).read_bytes()
    info = json.loads(audit)
    first, last = info["first"], info["last"]
    if (info["schemaVersion"] != 1 or info["sources"] != ["unEnergyBalances"] or
            "United Nations Statistics Division" not in info["credit"] or
            "attribution to UNdata and UNSD" not in info["licence"] or
            not info["changes"] or info["units"] != "TJ" or first != 1990 or last < first or
            not info["files"]):
        raise ValueError("Unexpected energy metadata")
    header = ("schemaVersion", "sources", "credit", "licence", "changes", "accessed",
              "units", "sdmxTest", "first")
    expected = {}
    for name, row in info["inputs"].items():
        if (not row["url"].startswith("https://data.un.org/WS/rest/data/UNSD,DF_UNData_EnergyBalance,") or
                not all(re.fullmatch("[0-9a-f]{64}", row.get(key, ""))
                        for key in ("csvSha256", "xmlSha256")) or
                type(row["observations"]) is not int or row["observations"] <= 0):
            raise ValueError(f"Invalid energy balance source for {name}")
        expected[name] = row["observations"]
    expected.update(info["generation"]["observations"])
    counts = defaultdict(int)
    signed = {
        "electricityExports", "electricityLosses", "electricityOwnUse", "plantElectricity",
        "plantHeat", "chpElectricity", "chpHeat", "exports", "marineBunkers", "aviationBunkers",
        "stockChanges", "statisticalDifference", "transfers", "transformation", "ownUse", "losses",
        "chpBalance", "chpPrimaryCoalPeat", "chpCoalPeatProducts", "chpPrimaryOil", "chpOilProducts",
        "chpGas", "chpBiofuelsWaste", "chpNuclear", "electricityToHeat",
        "electricityStatisticalDifference", "heatStatisticalDifference", "heatExports",
        "heatOwnUse", "heatLosses", "heatOnly",
    }
    # Release 1.1.0 used a national export. From 1.2.0 these transactions come
    # from separate global inputs and each area can have a different subset.
    extra = {}
    if "denmark" in info:
        dk = info["denmark"]
        extra = dk["counts"]
        if (not extra or "208" not in info["files"] or set(extra) != set(dk["series"]) or
                set(extra) & set(expected) or sum(extra.values()) > dk["observations"] or
                not dk["url"].endswith("/208...HSO?startPeriod=1990") or
                set(dk["sha256"]) != {"dk-audit.csv", "dk-audit.xml"} or
                not all(re.fullmatch("[0-9a-f]{64}", pin) for pin in dk["sha256"].values())):
            raise ValueError("Invalid Denmark energy audit metadata")
        expected.update(extra)
    dataset("energy", audit)
    for area, pin in sorted(info["files"].items()):
        if not re.fullmatch(r"[0-9]{3}", area):
            raise ValueError("Invalid energy reporting area")
        raw = (folder / f"{area}.json").read_bytes()
        if pin != {"bytes": len(raw), "sha256": digest(raw)}:
            raise ValueError(f"Energy file mismatch for {area}")
        country = json.loads(raw)
        if (country["area"] != area or "final" not in country["series"] or
                any(country[key] != info[key] for key in header)):
            raise ValueError(f"Unexpected energy metadata for {area}")
        if set(country["series"]) & set(extra) != (set(extra) if area == "208" else set()):
            raise ValueError(f"Denmark transactions misplaced in {area}")
        for field, column in country["series"].items():
            values = column["tj"]
            observed = {first + i for i, value in enumerate(values) if value is not None}
            if (len(values) != last - first + 1 or not observed or
                    any(type(v) not in (int, float) or not math.isfinite(v) or
                        (v < 0 and field not in signed) for v in values if v is not None) or
                    not set(column["estimates"]) <= observed or
                    not column["notes"].keys() <= {str(year) for year in observed}):
                raise ValueError(f"Invalid {field} in {area}")
            counts[field] += len(observed)
        dataset(area, raw)
    if counts != expected:
        raise ValueError("Energy observation counts disagree with the archive")


def us_history(folder, dataset):
    """Keep national totals, reconstructed inputs and UN balances separate."""
    notes = (folder / "sources.json").read_bytes()
    meta = json.loads(notes)
    raw = (folder / "us-history.csv").read_bytes()
    if (meta["schemaVersion"] != 1 or meta["sha256"] != digest(raw)
            or meta["sources"] != ["eiaUsHistory", "oconnorCleveland2014", "unEnergyBalances"]
            or set(meta["codes"]) != {"", "NA", "n/a", "<0.0005", "0"}
            or len(meta["credits"]) != 3
            or any(not all(row.get(k) for k in ("credit", "terms", "changes")) for row in meta["credits"])
            or meta["credits"][1]["terms"] != "https://creativecommons.org/licenses/by/4.0/"
            or len(meta["inputs"]) != 7 or any(not re.fullmatch("[0-9a-f]{64}", row["sha256"])
                                             for row in meta["inputs"])):
        raise ValueError("Invalid US history provenance or checksum")
    header = ("year period coal gas petroleum coke_net_imports fossil nuclear hydro geothermal solar "
              "wind fuelwood wood_and_derivatives waste biofuels biomass renewable electricity_net_imports "
              "primary_total study_wind_PJ study_water_PJ study_coal_PJ un_supply_TJ un_final_TJ").split()
    rows = raw.decode("ascii").splitlines()
    wood = set(range(1635, 1846, 10))
    annual = set(range(1850, 1946, 5)) | set(range(1949, 2026))
    study = set(range(1800, 2011, 10))
    years = sorted(wood | annual | study)
    if not rows or rows[0] != ",".join(header) or len(rows) != len(years) + 1:
        raise ValueError("Unexpected US history columns or coverage")
    for year, line in zip(years, rows[1:]):
        cells = line.split(",")
        period = "wood_decade" if year in wood else "annual" if year in annual else ""
        if len(cells) != len(header) or cells[:2] != [str(year), period]:
            raise ValueError(f"Unexpected US history period for {year}")
        for name, cell in zip(header[2:], cells[2:]):
            if name.startswith("study_"):
                covered = year in study
            elif name.startswith("un_"):
                covered = 1990 <= year <= 2024
            elif name in ("coal", "gas", "petroleum", "fossil", "hydro", "renewable",
                          "electricity_net_imports", "primary_total"):
                covered = bool(period)
            elif name == "fuelwood":
                covered = bool(period) and year <= 1945
            else:
                covered = year >= 1949
            if not covered and not cell:
                continue
            if covered and not name.startswith(("un_", "study_")) and cell in ("NA", "n/a", "<0.0005"):
                continue
            sign = "-?" if name.endswith("_net_imports") else ""
            if not covered or not re.fullmatch(sign + r"\d+(?:\.\d+)?", cell):
                raise ValueError(f"Invalid {name} in {year}")
    dataset("us-history", raw, ".csv")
    dataset("sources", notes)


def sweden_balances(folder, dataset):
    """Validate the two stages independently, retaining the Swedish disclosure codes."""
    raw = (folder / "se-balances.csv").read_bytes()
    notes = (folder / "sources.json").read_bytes()
    meta = json.loads(notes)
    if (meta["schemaVersion"] != 1 or meta["sha256"] != digest(raw)
            or meta["sources"] != ["energimyndighetenBalances", "unEnergyBalances"]
            or [item["credit"] for item in meta["credits"]] != [
                "Bearbetad statistik från Energimyndighetens webbplats.",
                "UNdata, United Nations Statistics Division, Energy Balances 1.0."]
            or not all(item["terms"] and item["changes"] for item in meta["credits"])
            or not meta["supplyNotes"] or not meta["finalNotes"] or not meta["accounting"]
            or set(meta["codes"]) != {"", "..", "0.000"}
            or [item["id"] for item in meta["inputs"]] != ["EN0202_1", "EN0202_8", "B07_GA", "B25_FEC"]
            or any(not re.fullmatch("[0-9a-f]{64}", item["sha256"]) for item in meta["inputs"])):
        raise ValueError("Invalid Swedish balance provenance or checksum")

    header = ("year supply_biofuels_TWh supply_coal_coke_TWh supply_oil_TWh supply_gas_TWh "
              "supply_other_TWh supply_nuclear_fuel_TWh supply_primary_heat_TWh supply_hydro_TWh "
              "supply_wind_TWh supply_solar_TWh electricity_net_imports_TWh supply_TWh "
              "final_biofuels_TWh final_coal_coke_TWh final_oil_TWh final_gas_TWh final_other_TWh "
              "final_district_heat_TWh final_electricity_TWh final_TWh un_supply_TJ un_final_TJ").split()
    lines = raw.decode("ascii").splitlines()
    if len(lines) != 57 or lines[0].split(",") != header:
        raise ValueError("Unexpected Swedish balance columns or coverage")
    for year, line in enumerate(lines[1:], start=1970):
        row = line.split(",")
        if len(row) != len(header) or row[0] != str(year):
            raise ValueError(f"Invalid Swedish balance year {year}")
        for name, cell in zip(header[1:], row[1:]):
            if name.startswith("un_") and not 1990 <= year <= 2024:
                valid = cell == ""
            elif ((name == "supply_solar_TWh" and year <= 2010)
                  or (name == "final_other_TWh" and year <= 1982)):
                valid = cell == ".."
            else:
                sign = "-?" if name == "electricity_net_imports_TWh" else ""
                valid = re.fullmatch(sign + r"\d+\.\d{3}", cell)
            if not valid:
                raise ValueError(f"Invalid {name} in {year}")
        # Integer GWh avoid rounding errors. Allow half a unit per reported part and total.
        for stage in (row[1:13], row[13:21]):
            *parts, total = [int(value.replace(".", "")) for value in stage if value != ".."]
            if 2 * abs(sum(parts) - total) > len(parts) + 1:
                raise ValueError(f"Swedish balance does not reconcile in {year}")
    dataset("se-balances", raw, ".csv")
    dataset("sources", notes)


def energy_rates(folder, dataset):
    """Recalculate each rate using only the matched stage and full calendar year."""
    raw = (folder / "energy-rates.csv").read_bytes()
    notes = (folder / "sources.json").read_bytes()
    meta = json.loads(notes)
    if (meta["schemaVersion"] != 1 or meta["sha256"] != digest(raw)
            or meta["sources"] != ["eiaUsHistory", "energimyndighetenBalances", "usCensusResidents", "worldBankWdi"]
            or len(meta["credits"]) != 4
            or any(not item["credit"] or not item["terms"] for item in meta["credits"])
            or meta["credits"][1]["credit"] != "Bearbetad statistik från Energimyndighetens webbplats."
            or meta["credits"][3]["licence"] != "https://creativecommons.org/licenses/by/4.0/"
            or not all(meta[key] for key in ("US", "SE", "limits", "method", "changes"))
            or [item["id"] for item in meta["inputs"]] != [
                "US_primary_total", "SE_supply_and_final", "P25-465", "HS-1", "SP.POP.TOTL"]
            or any(not re.fullmatch("[0-9a-f]{64}", item["sha256"]) for item in meta["inputs"])):
        raise ValueError("Invalid energy rate provenance or checksum")

    def totals(path, index):
        source = (SITE / "releases" / path).read_bytes()
        if digest(source) != meta["inputs"][index]["sha256"]:
            raise ValueError("Unexpected national energy input")
        return {int(row["year"]): row for row in csv.DictReader(source.decode().splitlines())}

    us = totals("us-history-1.0.0/us-history.csv", 0)
    se = totals("se-balances-1.0.0/se-balances.csv", 1)
    header = ("year days US_population US_population_source US_primary_TJ US_primary_W_per_person "
              "SE_population SE_population_source SE_international_aviation SE_supply_TJ "
              "SE_supply_W_per_person SE_final_TJ SE_final_W_per_person").split()
    lines = raw.decode("ascii").splitlines()
    if len(lines) != 78 or lines[0].split(",") != header:
        raise ValueError("Unexpected energy rate columns or years")
    population = ["year,US_population,SE_population"]

    def pair(tj, people, days):
        if not re.fullmatch("[1-9][0-9]*", people):
            raise ValueError("Expected positive population")
        watts = tj * 10**12 / (int(people) * days * 86400)
        return [f"{tj:.3f}", f"{watts:.4f}"]

    for year, line in enumerate(lines[1:], 1949):
        row = line.split(",")
        if len(row) != len(header):
            raise ValueError(f"Wrong field count for {year}")
        days = 365 + calendar.isleap(year)
        basis = "P25-465" if year == 1949 else "HS-1" if year < 1980 else "WDI"
        expected = [str(year), str(days), row[2], basis]
        expected.extend(pair(Decimal(us[year]["primary_total"]) * Decimal("1055055.85262"), row[2], days))
        if year < 1970:
            expected.extend([""] * 7)
        else:
            expected.extend([row[6], "WDI", "included" if year < 1990 else "excluded"])
            for field in ("supply_TWh", "final_TWh"):
                expected.extend(pair(Decimal(se[year][field]) * 3600, row[6], days))
        if row != expected:
            raise ValueError(f"Energy rate or scope mismatch for {year}")
        population.append(f"{year},{row[2]},{row[6]}")
    if digest(("\n".join(population) + "\n").encode()) != meta["populationSha256"]:
        raise ValueError("Population checksum mismatch")
    dataset("energy-rates", raw, ".csv")
    dataset("sources", notes)


def national_biomass(folder, dataset):
    """Check individual fuel observations against the published reporting panel."""
    raw = (folder / "biomass.csv").read_bytes()
    notes = (folder / "sources.json").read_bytes()
    meta = json.loads(notes)
    products = ("5110", "5120", "5130", "5140", "5150", "5160")
    flows = ("01", "085CH", "12", "1231")
    panel = SITE / "releases" / "energy-1.2.0"
    reference = json.loads((panel / "energy.json").read_bytes())
    inputs = meta["inputs"]
    if (meta["schemaVersion"] != 1 or meta["sha256"] != digest(raw)
            or meta["sources"] != ["unEnergyBalances"]
            or not all(label in meta["credit"] for label in ("UNdata", "United Nations Statistics Division"))
            or meta["terms"] != ["https://data.un.org/Host.aspx?Content=UNdataUse",
                                  "https://data.un.org/_Docs/Energy_Statistics_Database_notes_UNdata.pdf#page=4"]
            or not all(meta[k] for k in ("licence", "changes", "conversion", "columns", "limits", "accessed"))
            or meta["sdmxTest"] is not True or "Test=true" not in meta["checks"]
            or (meta["first"], meta["last"], meta["units"]) != (1990, 2024, "TJ")
            or set(meta["products"]) != set(products) or set(meta["flows"]) != set(flows)
            or set(meta["status"]) != {"A", "E"}
            or inputs["panel"]["csvSha256"] != reference["inputs"]["final"]["csvSha256"]
            or inputs["panel"]["observations"] != 7367 or inputs["commodities"]["observations"] != 56072
            or any(not re.fullmatch("[0-9a-f]{64}", inputs[k][h]) for k, h in (
                ("commodities", "csvSha256"), ("commodities", "xmlSha256"), ("labels", "xmlSha256")))):
        raise ValueError("Invalid biomass provenance or checksum")

    rows = csv.reader(raw.decode().splitlines(), strict=True)
    fields = [f"{p}_{f}_{s}" for p in products for f in flows for s in ("tj", "status")]
    if next(rows, None) != ["area", "name", "year", *fields]:
        raise ValueError("Invalid biomass columns")
    previous = ("", "")
    names = {}
    flags = defaultdict(int)
    size = zeros = 0
    for row in rows:
        if len(row) != 3 + len(fields) or not any(row[3:]):
            raise ValueError("Invalid biomass row")
        area, name, year = row[:3]
        if (area not in reference["files"] or not name or names.setdefault(area, name) != name
                or (area, year) <= previous or not re.fullmatch(r"199[0-9]|20[01][0-9]|202[0-4]", year)):
            raise ValueError("Invalid or duplicate biomass reporting area and year")
        if previous[0] != area:
            annual = json.loads((panel / f"{area}.json").read_bytes())
            final = annual["series"]["final"]["tj"]
        if final[int(year) - annual["first"]] is None:
            raise ValueError("Missing balance panel year")
        previous = area, year
        size += 1
        for value, flag in zip(row[3::2], row[4::2]):
            if value or flag:
                if flag not in ("A", "E") or not re.fullmatch(r"(0|[1-9][0-9]*)(\.[0-9]*[1-9])?", value):
                    raise ValueError("Invalid biomass value or status")
                zeros += value == "0"
            flags[flag] += 1
    if (meta["coverage"] != dict(areas=len(names), areaYears=size, observations=flags["A"] + flags["E"],
                                A=flags["A"], E=flags["E"], zeros=zeros, missingPairs=flags[""],
                                excludedObservations=1780, excludedAreaYears=348)
            or (len(names), size, flags["A"], flags["E"], zeros) != (212, 6993, 30122, 24170, 469)):
        raise ValueError("Unexpected biomass coverage")
    dataset("biomass", raw, ".csv")
    dataset("sources", notes)


def release(root, version, source=None):
    """A correction gets a new manifest. Every PNG is stored once across all versions."""
    if not re.fullmatch(r"(?:(?:currents|relief|energy|energy-rates|national-biomass|us-history|se-balances|mekong|ground|flares|wells|mines|mine-outlines|dams|night-lights|fertiliser|built-up|groundwater|land-water|ocean-acidity|haze|ozone|forest-loss|farmland|heat-work|moon-impact)-)?\d+\.\d+\.\d+", version):
        raise ValueError("Expected a numeric, currents, relief, energy, energy-rates, national-biomass, us-history, se-balances, mekong, ground, flares, wells, mines, mine-outlines, dams, night-lights, fertiliser, built-up, groundwater, land-water, ocean-acidity, haze, ozone, forest-loss, farmland, heat-work or moon-impact release")
    currents = version.startswith("currents-")
    folder = root / version
    build = source is not None
    if build and folder.exists():
        raise FileExistsError(folder)
    entries = []
    objects = set()
    binaries = {}

    def dataset(name, data, extension=".json"):
        filename = name + extension
        put(folder / filename, data, build)
        entries.append(dict(id=name, file=filename, bytes=len(data), sha256=digest(data)))

    def images(series, subdir, credit, first, last, size):
        dates = list(months(first, last))
        if build and sorted(p.stem for p in (source / subdir).glob("*.png")) != dates:
            raise ValueError(f"Missing or extra month in {series}")
        groups = defaultdict(list)
        for date in dates:
            groups[date[:3] + "0"].append(date)
        for decade, group in groups.items():
            name = f"{series}-{decade}"
            rows = []
            if not build:
                stored = json.loads((folder / f"{name}.json").read_bytes())["months"]
            for i, date in enumerate(group):
                if build:
                    raw = (source / subdir / f"{date}.png").read_bytes()
                    sha = digest(raw)
                else:
                    sha = stored[i][2]
                    if not re.fullmatch("[0-9a-f]{64}", sha):
                        raise ValueError("Invalid digest")
                    raw = (root / "objects" / f"{sha}.png").read_bytes()
                    if digest(raw) != sha:
                        raise ValueError(f"Corrupt image for {date}")
                validate_image(raw, size)
                path = root / "objects" / f"{sha}.png"
                if build:
                    put(path, raw, True)
                objects.add(path)
                rows.append([date, len(raw), sha])
            dataset(name, encode(dict(schemaVersion=1, sources=[credit], months=rows)))

    if version.startswith("flares-"):
        provider = "flares"
        raw = ((source or folder) / "flares.json").read_bytes()
        flares(raw)
        dataset("flares", raw)
    elif version.startswith("wells-"):
        provider = "wells"
        raw = ((source or folder) / "wells.json").read_bytes()
        wells(raw)
        dataset("wells", raw)
    elif version.startswith("dams-"):
        provider = "dams"
        raw = ((source or folder) / "dams.json").read_bytes()
        dams(raw)
        dataset("dams", raw)
    elif version.startswith("night-lights-"):
        provider = "night-lights"
        raw = ((source or folder) / "night-lights.json").read_bytes()
        objects = night_lights(root, raw, source)
        dataset("night-lights", raw)
    elif version.startswith("fertiliser-"):
        provider = "fertiliser"
        raw = ((source or folder) / "fertiliser.json").read_bytes()
        objects = fertiliser(root, raw, source)
        dataset("fertiliser", raw)
    elif version.startswith("built-up-"):
        provider = "built-up"
        raw = ((source or folder) / "built-up.json").read_bytes()
        objects = built_up(root, raw, source)
        dataset("built-up", raw)
    elif version.startswith("land-water-"):
        provider = "land-water"
        raw = ((source or folder) / "land-water.json").read_bytes()
        objects = land_water(root, raw, source)
        dataset("land-water", raw)
    elif version.startswith("haze-"):
        provider = "haze"
        raw = ((source or folder) / "haze.json").read_bytes()
        objects = haze(root, raw, source)
        dataset("haze", raw)
    elif version.startswith("ozone-"):
        provider = "ozone"
        raw = ((source or folder) / "ozone.json").read_bytes()
        objects = ozone(root, raw, source)
        dataset("ozone", raw)
    elif version.startswith("forest-loss-"):
        provider = "forest-loss"
        raw = ((source or folder) / "forest-loss.json").read_bytes()
        objects = forest_loss(root, raw, source)
        dataset("forest-loss", raw)
    elif version.startswith("farmland-"):
        provider = "farmland"
        raw = ((source or folder) / "farmland.json").read_bytes()
        objects = farmland(root, raw, source)
        dataset("farmland", raw)
    elif version.startswith("ocean-acidity-"):
        provider = "ocean-acidity"
        raw = ((source or folder) / "ocean-acidity.json").read_bytes()
        objects = ocean_acidity(root, raw, source)
        dataset("ocean-acidity", raw)
    elif version.startswith("heat-work-"):
        provider = "heat-work"
        raw = ((source or folder) / "heat-work.json").read_bytes()
        objects = heat_work(root, raw, source)
        dataset("heat-work", raw)
    elif version.startswith("groundwater-"):
        provider = "groundwater"
        raw = ((source or folder) / "groundwater.json").read_bytes()
        groundwater(raw)
        dataset("groundwater", raw)
    elif version.startswith("mines-"):
        provider = "mines"
        raw = ((source or folder) / "mined-land.json").read_bytes()
        mines(raw)
        dataset("mined-land", raw)
    elif version.startswith("mine-outlines-"):
        provider = "mine-outlines"
        for path in sorted((source or folder).glob("*.json")):
            if path.name == "manifest.json":
                continue
            if not re.fullmatch(r"[ns]\d\d[ew]\d{3}", path.stem):
                raise ValueError("Unexpected square name")
            raw = path.read_bytes()
            outline(path.stem, raw)
            dataset(path.stem, raw)
    elif version.startswith("se-balances-"):
        provider = "se-balances"
        sweden_balances(source or folder, dataset)
    elif version.startswith("us-history-"):
        provider = "us-history"
        us_history(source or folder, dataset)
    elif version.startswith("national-biomass-"):
        provider = "national-biomass"
        national_biomass(source or folder, dataset)
    elif version.startswith("energy-rates-"):
        provider = "energy-rates"
        energy_rates(source or folder, dataset)
    elif version.startswith("energy-"):
        provider = "energy"
        energy(source or folder, build, dataset)
    elif version.startswith("moon-impact-"):
        provider = "moon-impact"
        raw = ((source or folder) / "moon-impact.json").read_bytes()
        binaries = impact(raw, source or folder)
        for name, data in binaries.items():
            put(folder / name, data, build)
        dataset("moon-impact", raw)
    elif version == "mekong-1.0.0":
        provider = "mekong"
        objects = mekong(root, source, dataset)
    elif version.startswith("mekong-"):
        raise ValueError("Unknown Mekong release")
    elif version.startswith("relief-"):
        provider = "relief"
        objects = relief(root, folder, source, dataset)
    elif version.startswith("ground-"):
        provider = "ground"
        objects = ground(root, folder, source, dataset)
    elif currents:
        provider = "currents"
        header = (source / "ocean-currents/index.json" if build else folder / "ocean-currents.json").read_bytes()
        info = json.loads(header)
        depths = [{"id": "surface", "metres": 1, "bound": 1}, {"id": "1500m", "metres": 1500, "bound": 0.2}]
        if (info["sources"] != ["iapCurrents"] or info["depths"] != depths or
                info["first"] != "1940-01" or info["last"] != "2021-12" or
                (info["columns"], info["rows"]) != (361, 181) or info["equator"] != 3 or
                info["units"] != "m/s" or info["files"] != "<depth>/YYYY-MM.png" or
                "33685.11.IOCAS.20220530.003" not in info["credit"] or
                "https://creativecommons.org/licenses/by/4.0/" not in info["licence"]):
            raise ValueError("Unexpected currents metadata")
        dataset("ocean-currents", header)
        for depth in depths:
            name = depth["id"]
            images("ocean-currents-" + name, "ocean-currents/" + name,
                   "iapCurrents", info["first"], info["last"], (361, 181))
    else:
        provider = "earth"
        for series, (credit, first, size) in SERIES.items():
            header = (source / series / "index.json" if build else folder / f"{series}.json").read_bytes()
            info = json.loads(header)
            if (info["sources"] != [credit] or info["first"] != first or
                    (info["columns"], info["rows"]) != size or info["bound"] != 4 or
                    info["units"] != "°C" or info["files"] != "YYYY-MM.png" or
                    (series == "enso-ersst" and info["last"] != "1981-08")):
                raise ValueError(f"Unexpected metadata in {series}")
            dataset(series, header)
            images(series, series, credit, first, info["last"], size)

    manifest = encode(dict(schemaVersion=1, source=provider, release=version, datasets=entries))
    if len(manifest) > 65536 or any(e["bytes"] > 1048576 for e in entries):
        raise ValueError("Release exceeds reader limits")
    put(folder / "manifest.json", manifest, build)
    if {p.name for p in folder.iterdir()} != {"manifest.json", *(e["file"] for e in entries), *binaries}:
        raise ValueError("Unexpected release files")
    print(version, digest(manifest), len(objects), "unique images")
    return objects


def verify(site):
    paths = list(site.rglob("*"))
    if any(p.is_symlink() for p in paths):
        raise ValueError("Symlink in published files")
    root = site / "releases"
    expected = set()
    for folder in sorted(root.iterdir()):
        if folder.name != "objects":
            expected.update(release(root, folder.name))
    if not expected or expected != set((root / "objects").iterdir()):
        raise ValueError("Empty release or unreferenced objects")
    files = [p for p in paths if p.is_file()]
    total = sum(p.stat().st_size for p in files)
    print(f"{len(files):,} files, {total:,} bytes")
    if total > BUDGET:
        raise ValueError("Earth exceeds its 750 MB budget")
    if total > WARNING:
        print("::warning::Earth exceeds 550 MB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", metavar="VERSION")
    parser.add_argument("--from-data", type=Path)
    args = parser.parse_args()
    if bool(args.build) != bool(args.from_data):
        parser.error("Use --build and --from-data together")
    if args.build:
        release(SITE / "releases", args.build, args.from_data)
    verify(SITE)
