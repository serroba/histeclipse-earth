# Histeclipse Earth

[Energy balances, terrain, close-up ground, monthly ocean maps, gas flares, oil and gas wells, mined land, mines' outlines, dams, night lights, fertiliser, built-up land, groundwater, land water, ocean acidity, haze, the ozone layer, forest loss, farmland, heat and work and a simulated Moon-forming impact](https://serroba.github.io/histeclipse-earth/) for [Histeclipse](https://histeclipse.limits.world/). The viewer owns the UI. This repository publishes the derived data, credits and checks for [the storage epic](https://github.com/serroba/histeclipse/issues/1996).

## Before adding a dataset

Use [the viewer's placement guide](https://github.com/serroba/histeclipse/blob/main/docs/scientific-providers.md#choosing-where-data-lives). For new data, recommend a repository for each part. If the user has not already specified or approved the destination, ask once for confirmation before importing or publishing. Give estimated bytes including old versions, requests and transfer per visit and per month, rights and fallback.

Keep common numbers, navigation, indexes and coarse maps in the Cloudflare-fronted viewer. Send optional Earth detail here on demand via GitHub Pages. Space data belongs with [Universe](https://github.com/serroba/histeclipse-universe). Keep raw inputs in the archive. Check [Pages bandwidth and site limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) separately for each site. Direct requests here bypass Cloudflare. Avoid bulk prefetch and never enable metered services or overages without explicit approval and a spending limit.

## Bandwidth monitoring

Open the viewer’s [daily Bandwidth run](https://github.com/serroba/histeclipse/actions/workflows/bandwidth.yml) and check the **earth** rows. Ordinary startup should make zero requests here. The level 4 terrain close-up is a repeatable sample. Estimate ocean animation and panning separately. Run the check again after the viewer adopts a new pin.

Follow the [bandwidth guide](https://github.com/serroba/histeclipse/blob/main/docs/scientific-providers.md#bandwidth-monitoring) for the rolling 30-day Honeycomb query. Filter `bandwidth.site = earth` and report body bytes, measured responses and total observed fetches. Missing sizes are unknown. Browser cache hits can repeat and direct downloads outside the viewer are invisible. Cloudflare only sees the viewer. Keep the provider static and avoid adding analytics scripts, keys or duplicate jobs here.

## PR storage report

Every pull request gets a **Pages storage** summary in **Checks → Verify and publish**. See the **Report Pages storage and growth** step for the same figures. The job compares every file under `docs/` in the proposed merge with the exact base commit, including retained releases. It lists file counts, signed changes in uncompressed bytes, remaining space, the five largest groups and the five biggest changes including deletions. Git history and monthly bandwidth are separate.

Earth warns above 550,000,000 bytes and fails above 750,000,000. Count shared objects once. Publishing a correction should add only new objects and metadata. Use [the viewer's placement guide](https://github.com/serroba/histeclipse/blob/main/docs/scientific-providers.md#choosing-where-data-lives) before adding data. Explain significant growth and the remaining budget in the PR.

To compare your working tree with a current local `origin/main` on Python 3.10+, run

```sh
python3 -B -m scripts.site_size --base "$(git rev-parse origin/main)"
```

## Reproduce ENSO 1.0.0

The source is the [pinned Histeclipse tree](https://github.com/serroba/histeclipse/tree/90b9f2d955224f7a545ef93b74c2c88e4cbbe7ef/public/data). The original processing steps are in its [pipeline](https://github.com/serroba/histeclipse/blob/90b9f2d955224f7a545ef93b74c2c88e4cbbe7ef/docs/rebuild.md). The publisher copies both NOAA headers and all 2,074 derived PNGs byte for byte. Keep raw downloads in the archive. Read [the credits](docs/index.html) and the series headers for units, changes and terms.

Verify every published release offline with Python 3.10 or later.

```sh
python3 -B scripts/enso.py
python3 -B -m unittest discover -s tests -v
```

To reproduce the first release in an empty directory with a sibling frontend checkout, run from this repository.

```sh
root=$PWD
tmp=$(mktemp -d)
git -C ../histeclipse archive 90b9f2d955224f7a545ef93b74c2c88e4cbbe7ef public/data/enso-ersst public/data/enso-sst | tar -x -C "$tmp"
(cd "$tmp" && python3 -B "$root/scripts/enso.py" --build 1.0.0 --from-data public/data)
diff -r docs/releases/1.0.0 "$tmp/docs/releases/1.0.0"
```

## Format and updates

Pin the exact SHA-256 of `releases/1.0.0/manifest.json`. It lists the two series headers and one index per series and decade. Each index names the credit and contains rows of month (YYYY-MM), byte count and SHA-256. Resolve the digest under `releases/objects/<sha256>.png`. Check the index and image before decoding. Map dimensions and the 1981 transition are fixed by the series headers.

For a correction use a new version with `--build VERSION --from-data PATH`, update the landing page and test the old pin. Never edit a published release. Identical PNGs reuse the same path. CI checks continuity, dimensions, integrity, old files and all published bytes. The site warns above 550 MB and fails above 750 MB. After Pages deploys, check the live manifest, files and CORS from the viewer origin. Update the frontend pin separately. Roll back by restoring the previous pin.

## Reproduce currents-1.0.0

The [CAS record](https://msdc.qdio.ac.cn/data/metadata-special-detail?id=1530625175370862593) for [Cheng Lijing's monthly 1° currents](https://cstr.cn/33685.11.IOCAS.20220530.003) links its BY field to [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [the landing page](docs/index.html) for the attribution, CODC acknowledgement and changes. The [archived pipeline](https://github.com/serroba/histeclipse/blob/7da1ceed89ca94c33c6fd4704c8caebf01f4e7e9/data-pipeline/src/histeclipse_pipeline/ocean_currents.py) pins the monthly inputs. Use the original 1,968 PNGs and the corrected credit header. Run from this repository with the viewer alongside it.

```sh
root=$PWD
tmp=$(mktemp -d)
git -C ../histeclipse archive 7da1ceed89ca94c33c6fd4704c8caebf01f4e7e9 public/data/ocean-currents | tar -x -C "$tmp"
cp docs/releases/currents-1.0.0/ocean-currents.json "$tmp/public/data/ocean-currents/index.json"
(cd "$tmp" && python3 -B "$root/scripts/enso.py" --build currents-1.0.0 --from-data public/data)
diff -r docs/releases/currents-1.0.0 "$tmp/docs/releases/currents-1.0.0"
```

Each index is named `ocean-currents-<depth>-<decade>.json` with depth `surface` or `1500m`. Use the same monthly rows and shared PNG paths as ENSO. Publish a correction as `currents-X.Y.Z` independently of the numeric NOAA pin. Read [AGENTS.md](AGENTS.md) before adding another product.

## Terrain

Use the independent `relief-X.Y.Z` pin. [NOAA's ETOPO 2022 metadata](https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.ngdc.mgg.dem%3Aetopo_2022) specifies CC0. [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) places its maps in the public domain. Preserve both credits and the checksums in the grid. The [pipeline](https://github.com/serroba/histeclipse/blob/29238f5eb96c7598486a5f274117ecb7def07108/data-pipeline/src/histeclipse_pipeline/relief_tiles.py) produces three levels. Keep the two coarse levels in the viewer.

Reproduce the initial release offline from the original viewer checkout beside this repository.

```sh
root=$PWD
tmp=$(mktemp -d)
git -C ../histeclipse archive 29238f5eb96c7598486a5f274117ecb7def07108 public/textures/relief-tiles | tar -x -C "$tmp"
(cd "$tmp" && python3 -B "$root/scripts/enso.py" --build relief-1.0.0 --from-data public/textures/relief-tiles)
diff -r docs/releases/relief-1.0.0 "$tmp/docs/releases/relief-1.0.0"
```

For updates, pass the staged directory containing `manifest.json` and `4/` as `--from-data` with a new release name. Verify the manifest digest, then the named index. Each `relief-4.json` row gives `[x, y, bytes, sha256]`. Read `releases/objects/<sha256>.webp`. Coordinates start in the northwest. The 679 × 679 RGB image includes two neighbouring cells per edge. Height in metres is `256 * R + G - 11000`. Blue is 0 on land, 128 in lakes and 255 in ocean. Check adjacent borders including the longitude wrap, the sparse mask and the original pixels before publishing. Verify the live files and CORS before changing the viewer pin.

## Close-up ground

Use the independent `ground-X.Y.Z` pin. [NASA's Blue Marble Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/), April 2004, is in the public domain: credit NASA all the same. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/earth_tiles.py) halves NASA's eight tiles at 500 m, pinned by their SHA-256, and cuts them into level 5: 64 × 32 tiles of 675 pixels, about 0.93 km a pixel at the equator. The viewer keeps level 4 and the grid. Run it from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline earth-tiles --out "$stage"
python3 -B scripts/enso.py --build ground-1.0.0 --from-data "$stage"
```

The release is the grid, `ground-grid.json`, and eight lists of 256 tiles, one for each of NASA's: `ground-a1` to `ground-d1` in the north from 180°W, `ground-a2` to `ground-d2` in the south. A viewer reads only the lists its view needs. Each row of `tiles` gives `[x, y, bytes, sha256]`: read `releases/objects/<sha256>.webp`. Coordinates start in the northwest, `x` eastward and `y` southward, 5.625° a tile. The tiles are lossy WebPs. Version 1.0.0 holds the viewer's own files, byte for byte.

## Gas flares

Use the independent `flares-X.Y.Z` pin. [Zhizhin et al. (2026)](https://doi.org/10.5281/zenodo.23091822) is [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): keep the credit and the changes in the file, and keep it out of commercial use. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/gas_flares.py) pins the source files by digest. Run it from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline gas-flares --out "$stage"
python3 -B scripts/enso.py --build flares-1.0.0 --from-data "$stage"
```

The release is one file, `flares.json`. Each row of `flares` holds latitude, longitude, the kind's place in `kinds`, then millions of cubic metres of gas a year from `first` to `last`, null where there were too few clear nights to tell. `share` gives the part of each year's gas in the rows. The viewer reads it only when a reader picks the gas fires.

## Oil and gas wells

Use the independent `wells-X.Y.Z` pin. [OGIM v3.1](https://doi.org/10.5281/zenodo.24505991) is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): keep the credit and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/oil_gas_wells.py) pins the source, a GeoPackage of 3.8 GB, by digest. Keep that file in the archive. Run the pipeline from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline oil-gas-wells --out "$stage"
python3 -B scripts/enso.py --build wells-1.0.0 --from-data "$stage"
```

The release is one file, `wells.json`. Each row of `cells` holds latitude, longitude and the wells of no known date. Where some have one, the row goes on with the first one's place in `decades`, then the wells of that decade and each after it. `unlisted` names the countries that dig a hundredth or more of the world's oil and gas and have no well in the database. The viewer reads it only when a reader picks the wells.

## Mined land

Use the independent `mines-X.Y.Z` pin. [Xu et al.'s data set](https://doi.org/10.5281/zenodo.22922125) is marked CC BY 4.0, but its outlines were made in part from [Maus et al.'s](https://doi.org/10.1594/PANGAEA.942325), which are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). This release is therefore CC BY-SA 4.0: keep the credit, the licence and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/mined_land.py) pins the source, an archive of 89 MB, by digest. Keep that file in the archive. Run the pipeline from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline mined-land --out "$stage"
python3 -B scripts/enso.py --build mines-1.1.0 --from-data "$stage"
```

The release is one file, `mined-land.json`, in hectares. Each row of `cells` holds latitude, longitude and the mines' land never seen to change. Where some was, the row goes on with the first step's place in `ends`, then the land cleared in that step and each after it. Each step ends in the year `ends` gives, and the first starts in `first`. `cleared` and `regrown` are the world's. Since 1.1.0, `cellsRegrown` has a row for each cell, in the same order: the first step's place in `ends`, then the land seen to turn back to plants or crops in that step and each after it. A row is empty where none was. This is what covers the ground, not a mine put right, and it is far less sure than the clearing. Land can turn green more than once, so never take it from the land cleared. The viewer reads it only when a reader picks the mined land.

## Mines' outlines

Use the independent `mine-outlines-X.Y.Z` pin. They come from the same archive as [the mined land](#mined-land), with the same credit and the same licence, CC BY-SA 4.0. Run the [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/mine_outlines.py) with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline mine-outlines --out "$stage"
python3 -B scripts/enso.py --build mine-outlines-1.1.0 --from-data "$stage"
```

The release has a file for each square of 20° that holds the middle of a mine of 5 km² or more, named by its south-west corner: `s40w080.json`. Each row of `mines` holds the mine's number in the source, its land never seen to change, its land cleared in each step, its land seen green again in each step (since 1.1.0), all in hectares, and its rings. The first ring is its edge and the rest are holes. A ring starts with a latitude and a longitude, then has the steps to each next corner, in 1/2000 of a degree. Its last corner joins the first. Corners within 60 m of the line and holes under 5 ha are left out. The viewer reads only the squares in view, close up.

## Dams

Use the independent `dams-X.Y.Z` pin. [Global Dam Watch v1.0](https://doi.org/10.6084/m9.figshare.25988293) is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): keep the credit and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/dams.py) pins the source, an archive of 70 MB, by digest. Keep that file in the archive. Run the pipeline from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline dams --out "$stage"
python3 -B scripts/enso.py --build dams-1.0.0 --from-data "$stage"
```

The release is one file, `dams.json`, with three lists, each with the most room for water first. Each row of `dated` holds latitude, longitude, the year the dam was built and the room behind it in millions of cubic metres, null where the source has none. `standingBy` gives in place of that year the first one the dam is known to stand by. `undated` has no year. `gone` holds a dam's place in `dated` and the year it was removed or destroyed. `named` gives the names of the largest dams and of the largest of any year, by their place in `dated`. The viewer reads it only when a reader turns the dams on.

## Night lights

Use the independent `night-lights-X.Y.Z` pin. [Li et al.'s harmonised night lights](https://doi.org/10.6084/m9.figshare.9828827.v10) are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): keep the credit and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/night_lights.py) pins each of the 33 source files, 1.05 GB in all, by digest. Keep them in the archive. Run the pipeline from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline night-lights --out "$stage"
python3 -B scripts/enso.py --build night-lights-1.0.0 --from-data "$stage"
```

The release is one list, `night-lights.json`, and a picture for each year from 1992 to 2024 among the shared `objects/`. Each row of `years` holds the year, its picture's bytes and SHA-256, and the latitude of its northernmost light: the source's maps for 1997 to 2002 stop short of cities, at 58.8° in 2002. `olderTo` is the last year of the older satellites. A picture is a lossless WebP of 3600 × 1400 points, a tenth of a degree each, from 75°N to 65°S and 180°W to 180°E. Its red channel gives the brightness above 10 of 63, the mean over the point: `(byte / 252)² × 53`. Zero is dark, or too faint to tell. The viewer reads the list and the year shown, with the next three, only when a reader turns the lights on.

## Fertiliser

Use the independent `fertiliser-X.Y.Z` pin. [Lu and Tian's fertiliser maps](https://doi.org/10.1594/PANGAEA.863323) are [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/): keep the credit and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/fertiliser.py) pins the source archive, 8.7 MB, by digest. Keep it in the archive. Run the pipeline from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline fertiliser --out "$stage"
python3 -B scripts/enso.py --build fertiliser-1.0.0 --from-data "$stage"
```

The release is one list, `fertiliser.json`, and two pictures for each year from 1961 to 2013 among the shared `objects/`. `nutrients` holds `nitrogen` and `phosphorus`. Each has `most`, the largest amount a picture can say, and a row for each year: the year, its picture's bytes and SHA-256. A picture is a lossless WebP of 720 × 280 points, half a degree each, from 84°N to 56°S and 180°W to 180°E. Its red channel gives kilograms a year for each hectare of cropland: `((byte − 1) / 254)² × most`. Zero is the sea or unknown.

The source also has a file for each year from 1900 to 1960. Each is the 1961 map made smaller by a straight line, so they are left out: do not add them as a record. Ten cells round Mexico and Belize that jump to 445 grams of nitrogen a square metre in 2013, from 5 the year before, are left out as well.

## Built-up land

Use the independent `built-up-X.Y.Z` pin. [GISD30](https://doi.org/10.5281/zenodo.5220816) is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): keep the credit and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/built_up.py) pins the 12 source archives, 1.3 GB in all, by digest. Keep them in the archive. Run the pipeline from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline built-up --out "$stage"
python3 -B scripts/enso.py --build built-up-1.0.0 --from-data "$stage"
```

The release is one list, `built-up.json`, and a picture for 1985 and for every fifth year to 2020 among the shared `objects/`. Each row of `years` holds the year, its picture's bytes and SHA-256. A picture is a lossless WebP of 3600 × 1450 points, a tenth of a degree each, from 85°N to 60°S and 180°W to 180°E. Its red channel gives the share of the point's ground built or paved over by the year: `(byte / 252)²`. Zero is the sea, or land with next to nothing built. The viewer reads the list, the year shown and the next one only when a reader turns the layer on.

The source takes what is built never to be undone. Where it had no satellite pictures it takes the land not to have changed, so what was built before 2000 can show years late.

## Groundwater

Use the independent `groundwater-X.Y.Z` pin. [Jasechko et al.'s groundwater levels, aquifers and tables](https://doi.org/10.5281/zenodo.10003697) are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): keep the credit and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/groundwater.py) pins the three archives, 45 MB in all, by digest. Keep them in the archive. Run the pipeline from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline groundwater --out "$stage"
python3 -B scripts/enso.py --build groundwater-1.0.0 --from-data "$stage"
```

The release is one file, `groundwater.json`, in two parts. Each row of `aquifers`, the largest first, holds a name, the middle trend of its wells from 2000 to 2022 in metres deeper a year (below zero is shallower), how many wells that is from, and its rings. A ring starts with a latitude and a longitude, then has the steps to each next corner, in 1/100 of a degree. Its last corner joins the first. A few aquifers have a trend from one or two wells: say how many.

Each row of `squares` holds the south-west corner of a square of one degree, its wells, and a number for each year from 1950 to 2022: tenths of a metre deeper than in 2000, or null. Wells start and stop, so each square's years are lined up through the wells they share. The makers may not share every well, so four squares in five are in North America and most of the rest in Europe: a place without a square is not a place without a change. The viewer reads the file only when a reader turns the groundwater on.

## Land water

Use the independent `land-water-X.Y.Z` pin. [COST-G GravIS RL02](https://doi.org/10.5880/COST-G.GRAVIS_02_L3_TWS), by Boergens, Dobslaw and Dill, is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): keep the credit and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/land_water.py) pins the source file, 541 MB, by digest. Its makers add each month to the same file, so build from the archived copy. Run the pipeline from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline land-water --out "$stage"
python3 -B scripts/enso.py --build land-water-1.0.0 --from-data "$stage"
```

The release is one list, `land-water.json`, and a picture for each year from 2003 to 2025 but 2017 and 2018 among the shared `objects/`. A row of `years` holds the year, its picture's bytes and SHA-256. A picture is a lossless WebP of 360 × 180 squares of one degree, from 90°N and 180°W. A byte is the water on and under the land, in centimetres spread over the ground, against the mean of April 2002 to March 2020. It runs from `scale`'s least at byte 1 to its most at byte 255. Zero is sea, Greenland or Antarctica.

The satellites feel all the water at once: snow, ice, rivers, lakes, soil and groundwater. They blur it over some 300 km, so a square is not a measurement of its own. The seasons are taken out before a year is averaged, as the satellites missed months. The viewer keeps the trend and the land's total.

## Haze

Use the independent `haze-X.Y.Z` pin. The [CAMS global reanalysis, EAC4](https://doi.org/10.24381/fd75fff2), by the Copernicus Atmosphere Monitoring Service, is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): keep the credit, its two Copernicus notices and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/haze.py) asks the Atmosphere Data Store for the months, 85 MB, with an account's key, and pins them by a digest of their numbers. Run it from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline haze --out "$stage"
python3 -B scripts/enso.py --build haze-1.0.0 --from-data "$stage"
```

The release is one list, `haze.json`, and a picture for each year from 2003 among the shared `objects/`. A row of `years` holds the year, its picture's bytes and SHA-256. A picture is a lossless WebP of 360 × 180 squares of one degree, from 90°N and 180°W. A byte is the year's mean aerosol optical depth at 550 nm, from `scale`'s least at byte 1 to its most at byte 255. Zero is unknown.

It counts every particle in the whole depth of the air: desert dust and sea salt as well as smoke and pollution. It is a model kept to what satellites measured, and says little of the air at the ground. The viewer keeps the average, the change and the two curves.

## Ozone

Use the independent `ozone-X.Y.Z` pin. The [CAMS global reanalysis, EAC4](https://doi.org/10.24381/d58bbf47), by the Copernicus Atmosphere Monitoring Service, is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): keep the credit, its two Copernicus notices, the reference to [Inness et al. (2019)](https://doi.org/10.5194/acp-19-3515-2019) and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/ozone_shell.py) asks the Atmosphere Data Store for each season with an account's key, and pins them by a digest of their numbers. Run it from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline ozone-shell --out "$stage"
python3 -B scripts/enso.py --build ozone-1.0.0 --from-data "$stage"
```

The release is one list, `ozone.json`, and two pictures for each year from 2003 to 2025 among the shared `objects/`: July to September, and October to December. An entry of `pictures` holds its first day, its days, its bytes and SHA-256. A picture is a lossless WebP of 120 × 61 points a day, every three degrees from 90°N and 0°E, its 92 days one under the other. Red and green are the lower and upper heights, in kilometres, of the surface where ozone's partial pressure is 12 mPa, and blue is the total ozone in Dobson units. `raster` says how to read each. Red zero is the hole: no height holds that much ozone.

It is a model kept to what satellites measured, and its heights are no finer than the three to five kilometres between the levels read. Version 1.0.0 was repacked without loss from the PNGs the viewer served until then: every point was compared. The viewer keeps the October maps, the record and each day's area.

## Forest loss

Use the independent `forest-loss-X.Y.Z` pin. [Global Forest Change 2000–2025, v1.13](https://glad.earthengine.app/view/global-forest-change), by Hansen and others at the University of Maryland, is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as are [the forest of 2000 on a quarter degree](https://doi.org/10.5281/zenodo.21921989) and [the causes](https://doi.org/10.5281/zenodo.19485190). Keep the credit "Hansen/UMD/Google/USGS/NASA" and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/forest_loss.py) counts 280 tiles, 9.2 GB, one at a time, and pins the counts by a digest. Keep the tiles in the archive, outside both repositories. Run it from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline forest-loss --out "$stage"
python3 -B scripts/enso.py --build forest-loss-1.0.0 --from-data "$stage"
```

The release is one list, `forest-loss.json`, and a picture for each year from 2001 among the shared `objects/`. A row of `years` holds the year, its picture's bytes and SHA-256. A picture is a lossless WebP of 1440 × 720 squares of a quarter degree, from 90°N and 180°W. A byte is the share of the square's forest of 2000 lost in the year, as ((byte − 1) / 252) squared. Zero is unknown: under 5% of the square was forest.

Loss is not the same as deforestation: burnt or logged forest can grow back. The makers mapped the years before 2011 by an older method, so do not read a trend across them, and they ask that no area be worked out by counting the map's points. The viewer keeps the loss of all the years and its causes.

## Farmland

Use the independent `farmland-X.Y.Z` pin. [HYDE 3.3](https://doi.org/10.24416/UU01-94FNH0), by Klein Goldewijk and others at Utrecht University, is [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its files state. It is read from [the unmodified copy](https://doi.org/10.5281/zenodo.23208896) of its baseline maps on Zenodo. Its makers ask for [Klein Goldewijk et al. (2017)](https://doi.org/10.5194/essd-9-927-2017): keep all three DOIs and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/farmland.py) reads two files, 974 MB, pinned by their SHA-256. Keep them in the archive, outside both repositories. Run it from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline farmland --out "$stage"
python3 -B scripts/enso.py --build farmland-1.0.0 --from-data "$stage"
```

The release is one list, `farmland.json`, and 60 pictures among the shared `objects/`: one for each thousand years from 10,000 to 1000 BCE, each century from 1 CE to 1700, and each decade from 1710 to 2020. A row of `years` holds the astronomical year (10,000 BCE is -9999), its picture's bytes and SHA-256. A picture is a lossless WebP of 1440 × 720 squares of a quarter degree, from 90°N and 180°W. Red is cropland and green grazing land, each a share of the square's land, as ((byte − 1) / 252) squared. Zero is not land.

It is a reconstruction. From 1960 it follows what countries report to the FAO. Before that it is worked out from estimates of how many people lived where and how much land each needed, and the further back, the rougher it is. The viewer keeps the map of 2023 and the world's totals.

## Ocean acidity

Use the independent `ocean-acidity-X.Y.Z` pin. [OceanSODA-ETHZ v2025](https://doi.org/10.25921/m5wx-ja34), by Gregor and Gruber, is [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) in [its catalogue record](https://catalog.data.gov/dataset/oceansoda-ethz-a-global-gridded-dataset-of-the-surface-ocean-carbonate-system-for-seasonal). NOAA asks for the citation: keep the credit and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/ocean_acidity.py) pins the source file, 1.2 GB, by digest. Keep it in the archive. Run the pipeline from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline ocean-acidity --out "$stage"
python3 -B scripts/enso.py --build ocean-acidity-1.0.0 --from-data "$stage"
```

The release is one list, `ocean-acidity.json`, and a picture for each year from 1983 to 2024 among the shared `objects/`. A row of `years` holds the year, its picture's bytes and SHA-256. A picture is a lossless WebP of 360 × 180 squares of one degree, from 90°N and 180°W. Red is aragonite saturation, green is pH on the total scale, and blue is the change in hydrogen ions in percent against the mean of 1983 to 1987. `scales` gives each one's least, at byte 1, and most, at byte 255. Zero is land or unknown.

The maps are estimates. The makers filled the gaps between ships' measurements with machine learning. A square without all twelve months of a year has no value for that year, which leaves out seas under ice for part of it. The source gives values under much of the Arctic's ice for 1983 to 1992 and for 2024, and not for the years between. That is how the file was made, not a change in the ice: say so where the maps are shown.

## Heat and work

Use the independent `heat-work-X.Y.Z` pin. [Parsons et al.'s dataset](https://doi.org/10.5281/zenodo.5594470) is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and goes with [their paper of 2021](https://doi.org/10.1038/s41467-021-27328-y): keep the credit and the changes in the file. The [viewer's pipeline](https://github.com/serroba/histeclipse/blob/main/data-pipeline/src/histeclipse_pipeline/heat_work.py) pins the six source files, 3.4 GB, by digest. Keep them in the archive. Run the pipeline from the viewer's `data-pipeline/` with a fresh staging folder, then publish from this repository.

```sh
uv run --locked histeclipse-pipeline heat-work --out "$stage"
python3 -B scripts/enso.py --build heat-work-1.0.0 --from-data "$stage"
```

The release is one list, `heat-work.json`, and four pictures among the shared `objects/`. Each of `levels` holds how much warmer the world is than in 2001 to 2020, `picture` (that number, the bytes and the SHA-256), and the world's totals: `lost` in billions of hours a year, `wonBack` in percent of them, and `money` in billions of 2017 international dollars a year. A picture is a lossless WebP of 720 × 280 cells of half a degree, from 84°N and 180°W. Red is the hours a year one person loses, `((byte - 1) / 254)² × most`, and green those of them won back by moving three hours, with `mostWon`. Zero is the sea.

The hours are for heavy work in the shade, twelve hours on every day of the year, without cooling. The years 2001 to 2020 were already 0.99 °C warmer than 1850 to 1900. The world's totals keep today's population and earnings, so they are not a forecast: say so where they are shown.

## The Moon-forming impact

Use the independent `moon-impact-X.Y.Z` pin. Histeclipse ran the simulation itself, so there is no source to download. Its setup follows [Kegerreis et al. (2022)](https://doi.org/10.3847/2041-8213/ac8d96) and its materials [Reinhardt and Stadel (2017)](https://doi.org/10.1093/mnras/stx322): keep both in the credit, and the limits in `note`. The [simulator and exporter](https://github.com/serroba/histeclipse/tree/main/research/moon-impact) are in the viewer, with how to run them. Keep the snapshots, 666 MB, in the archive. Export into a fresh staging folder, then publish from this repository.

```sh
python3 -I research/moon-impact/export.py "$run" "$stage/canonical.bin" 17000
python3 -B scripts/enso.py --build moon-impact-1.0.0 --from-data "$stage"
```

`moon-impact.json` holds the credit, the limits and the size and SHA-256 of `canonical.bin`, 4,788,468 bytes. That file is zlib data. Unpacked, it holds the length of a JSON head as a little-endian 32-bit number, then:

1. The head: `count` particles, `times` in seconds from first contact, `reach`, `ball` and `drop` in Earth radii. `ball` is how big to draw a particle of the surface, and `drop` one thrown out.
2. A byte for each particle: 1 for iron, plus 2 if it came from the body that struck, plus 4 if it is one of the surface.
3. Places, x, y and z of each particle at each moment, y along the spin axis. The low bytes of every number come first, then the high bytes. Each number is a second difference from one moment to the next. Undo it, take the sign of `n / 4095` times its square, and multiply by `reach`.
4. A byte of heat for each particle at each moment, as a difference from the moment before. Undone, `n` stands for about 1000 + 9000 (`n` / 255)² kelvin, and is a rough guide only.
5. From the next multiple of four bytes, a 32-bit float for each particle: how far out its orbit settles, or 0 if it has none.

The viewer reads the release only when a reader opens the Moon's formation clock. Without it, the clock plays a simpler drawing.

## Mekong Delta

The [Mekong pilot](https://github.com/serroba/histeclipse/issues/2550) packs all six
comparisons into one 1800 × 1800 indexed PNG. Each red value is the class in
`mekong.json`. At 242,605 bytes it costs less than 36 separate tiles of the same
region. Only opening the close-up requests it. A thousand cold visits add about
0.25 GB. The globe still works when this release is unavailable.

1. Rebuild and independently check the class grid in the private Mekong archive as
   described in the viewer's publishing guide. Keep sources outside the site.
2. To reproduce in a fresh output tree, run
   `python3 -B scripts/enso.py --build mekong-1.0.0 --from-data "$stage"` with
   `classes.png` in the staging folder. The publisher requires the reviewed digest.
   Preserve the file, header and notices for every old version when correcting it.
3. Verify all three deployed files and CORS before the viewer pins the manifest.
   Elevation derivatives are CC BY-NC-SA 4.0. The Copernicus water mask retains its
   own terms and both notices on the landing page and in the header.

## National biomass

Offer the [CSV](docs/releases/national-biomass-1.0.0/biomass.csv) with its
[column guide and credits](docs/releases/national-biomass-1.0.0/sources.json)
on request. The [manifest](docs/releases/national-biomass-1.0.0/manifest.json)
covers both files. Cite [UNdata](https://data.un.org/Host.aspx?Content=UNdataUse)
and the [United Nations Statistics Division](https://data.un.org/_Docs/Energy_Statistics_Database_notes_UNdata.pdf#page=4).
The Energy Statistics Database XML carries `Test=true`. Its 56,072 observations
match the CSV from the same service. This checks transcription only.

The download covers 6,993 area-years in 212 reporting areas from 1990 to 2024.
It keeps 54,292 observations, including 24,170 estimates and 469 explicit zeros.
Blank pairs mark gaps. The balance panel has 7,367 area-years in 218 areas.
A common year label does not guarantee a common fiscal period or territory.

Read each stage separately. Household consumption is part of final use.
Charcoal production can use several feedstocks. Fuelwood sent to charcoal
plants appears as positive quantities or explicit zeros. Do not use these
figures to infer kiln efficiency, assign traditional use or increase national
or global totals.

For a new version, verify all input hashes in the notes against the private
archive. Compare annual CSV and XML keys, flags, units, multipliers, quantities
and factors. Keep exact area and year matches to the final energy panel from
`energy-1.2.0`. Keep area codes as three characters and use the commodity
database labels. Apply each row’s factor once to obtain TJ. Write the six
products in code order and the flows in order 01, 085CH, 12, 1231. Preserve a
value and status pair per flow. Sort by area and year, retain all decimal
digits except trailing fractional zeros and leave missing pairs empty.
Recheck the counts and source notes before packaging in a fresh directory.

```sh
python3 -B scripts/enso.py --build national-biomass-1.0.0 --from-data "$STAGE"
```

## Annual energy per person

[energy-rates-1.0.0](docs/releases/energy-rates-1.0.0/manifest.json) provides
[annual energy and population](docs/releases/energy-rates-1.0.0/energy-rates.csv)
for US primary consumption from 1949 and Swedish supply and final use from
1970, through 2025. Offer the [source notes](docs/releases/energy-rates-1.0.0/sources.json)
with the download. Retain the credits and all linked terms. Keep these national
rates separate from the viewer’s UN balances.

**Bearbetad statistik från Energimyndighetens webbplats.** We used the
18 November 2026 Swedish revision and US Energy Information Administration
Monthly Energy Review, December 2026. The US Census Bureau supplies the
earlier resident counts. Later US and all Swedish counts use The World Bank:
World Development Indicators, SP.POP.TOTL: UN Population Division, national
statistical offices, Eurostat and UNSD. Keep the [World Bank terms](https://www.worldbank.org/ext/en/legal/terms-conditions/datasets)
and [CC BY 4.0 licence](https://creativecommons.org/licenses/by/4.0/) with the data.

### Rebuild energy rates 1.0.0

Check all five input hashes in the notes. Keep the original population ZIP
and PDFs in the archive. Select one population for each matching calendar year.

1. In the US Census Bureau P-25 No. 465, PDF page 14, table 2, select the
   second numeric column for 1949. This gives July 1 residents including
   Alaska and Hawaii. Use the July 1 resident column of HS-1 for 1950–1979.
   US coverage is the 50 states and DC even before statehood. Multiply
   Census counts in thousands by 1,000. Do not include forces abroad.
2. Use the 16 December 2026 World Bank SP.POP.TOTL release for USA from 1980
   and SWE from 1970. US observations for 1960–1979 match the broader Census
   population including forces abroad. Retain the 1997 WDI estimate despite
   a 10,000 difference from rounded HS-1. Check the population digest against
   the year, US_population and SE_population columns as a separate CSV.
3. Take only primary_total from [US history](#us-energy-history) from 1949,
   in quadrillion Btu. Multiply by 1,055,055.85262 to obtain TJ. Convert the
   two [Swedish totals](#sweden-energy-balances) from TWh to TJ by multiplying
   by 3,600. Flag international aviation as included through 1989 and excluded
   from 1990 for both Swedish stages. Leave Swedish cells blank before 1970.
4. Divide each unrounded TJ value times 10¹² by the product of the resident
   count, number of calendar days and 86,400. Round TJ to three decimal
   places and W/person to four. Use the published column order, ascending
   years and ASCII with LF including the final newline.
5. Check the CSV hash in the source notes. Put the CSV and notes together
   in an empty staging directory. In a checkout containing the two previous
   releases and without the new one, run

```sh
python3 -B scripts/enso.py --build energy-rates-1.0.0 --from-data "$STAGE"
python3 -B -m unittest discover -s tests -v
```

## Sweden energy balances

[se-balances-1.0.0](docs/releases/se-balances-1.0.0/manifest.json) covers 56 annual
balances from 1970 through 2025. Offer the [CSV](docs/releases/se-balances-1.0.0/se-balances.csv)
on demand with its [source notes](docs/releases/se-balances-1.0.0/sources.json).
Normal startup and fallback use the viewer’s existing energy series.

**Bearbetad statistik från Energimyndighetens webbplats.** Histeclipse aligns the
Swedish annual tables, translates categories and notes and displays TWh to three
decimal places. Preserve this wording for processed statistics under the
[agency terms](https://www.energimyndigheten.se/statistik/statistik/anvandarvillkor/).
Credit [UNdata, United Nations Statistics Division](https://data.un.org/Host.aspx?Content=UNdataUse),
Energy Balances 1.0, accessed 30 December 2026, for the two comparison columns.

### Rebuild Sweden 1.0.0

Use the four inputs identified by SHA-256 and URL in the source notes. Retain
raw responses in the private archive. Changes need a new release.

1. Use the 18 November 2026 revision of the [annual tables](https://www.energimyndigheten.se/statistik/officiell-energistatistik/energibalanser/arlig-energibalans/).
   For each PxWeb API endpoint in the notes, GET the metadata and POST a JSON
   request. In `query` use one item per variable in metadata order, with the
   original `code` and a `selection` containing `filter` set to `item` and all
   variable `values`. Set `response.format` to `json-stat2`.
2. Take the reported values in year and carrier order. Keep the 12 supply
   fields from EN0202_1, including signed electricity imports less exports,
   and the 8 final fields from EN0202_8. Retain both published totals. Write
   the 41 missing solar entries and 13 missing final other-fuel entries as
   `..`. Keep reported zeros. Preserve both mandatory category notes and
   the notice of the gas revision in the translated notes. In particular,
   wind was grouped with hydro and international aviation with oil through 1989.
3. Request the UN inputs with `Accept: text/csv`. Take area 752, commodity
   B09_TE, transactions B07_GA and B25_FEC, unit HSO and multiplier 0. The
   70 records for 1990–2024 have ESTIMATE=N and empty footnotes. Leave other
   years blank in the UN columns. Keep TJ. For comparisons multiply Swedish
   TWh by 3,600 and use the matched UN stage as denominator.
4. Use the published header, ASCII with LF including a final newline, years
   in ascending order and three decimal places for numeric energy values.
   Verify the CSV digest against the notes and put both files in an empty
   staging directory. In a checkout without this release, run

```sh
python3 -B scripts/enso.py --build se-balances-1.0.0 --from-data "$STAGE"
python3 -B -m unittest discover -s tests -v
```

The offline checks verify the date range, missing codes, signed trade and each
stage’s sum of available carriers. They allow half the last displayed unit
per reported component and total. Differences between the national and UN
series remain visible.

## US energy history

[us-history-1.0.0](docs/releases/us-history-1.0.0/manifest.json) supplies an optional
[CSV](docs/releases/us-history-1.0.0/us-history.csv) and
[source notes](docs/releases/us-history-1.0.0/sources.json). Retain the credits, rights,
units and missing-value codes when sharing the file. Early estimates cover different
territories by fuel. Leave them off modern borders. Keep annual balances available
when the download fails.

### Rebuild the pilot

Use the seven archived inputs identified by SHA-256 in the source notes. Requests
to UNdata use `Accept: text/csv`. Later revisions may change the data. Always
issue a new release for changed bytes. The CSV uses the published header order,
ASCII, LF line endings including the final line, and years sorted numerically.
Join by year with blank cells outside each series. Never interpolate.

1. In the EIA October 2026 historical table, transcribe all nine columns in order
   into coal, gas, petroleum, fossil, hydro, fuelwood, renewable, electricity_net_imports
   and primary_total. Keep printed precision and NA. Replace the double dash
   with `n/a` and (s) with `<0.0005`. Strip the 1945 footnote marker.
   Use `wood_decade` for 1635–1845 and `annual` for 1850–1945. Before 1850 EIA
   uses 20 million Btu per cord. Wood coverage starts in twelve colonies plus
   Maine, Vermont and the DC area. Historical coal reflects production plus
   imports less exports, without a bilateral allocation.
2. Select annual (YYYY13) observations in 1949–2025 from the December 2026
   EIA Monthly Energy Review. Assign `annual` and keep the decimal values
   in quadrillion Btu, stripping fractional trailing zeros. Write NA for
   unavailable values. Table 1.3 series CLTCBUS, NNTCBUS, PMTCBUS, FFTCBUS,
   NUETBUS, HVTCBUS, GETCBUS, SOTCBUS, WYTCBUS, BMTCBUS, RETCBUS and TETCBUS
   give coal, gas, petroleum, fossil, nuclear, hydro, geothermal, solar, wind,
   biomass, renewable and primary_total respectively. Table 1.4c CCNIBUS and
   ELNIBUS give signed net coke and electricity imports. Divide Table 10.1
   WDTCBUS, WSTCBUS and BFTCBUS by 1,000 for wood and derivatives, waste and
   biofuels. Check BMTCBUS against Table 1.3. Fuelwood alone ends in 1945.
3. Read the last column of O’Connor and Cleveland (2014) Tables 1, 2 and 4
   for 1800–2010 every ten years. Keep their PJ precision and remove thousands
   separators. These inputs overlap EIA and include sailing and mills.
   Leave the EIA period blank where only the study supplies data.
4. For UN area 840 take B09_TE transactions B07_GA and B25_FEC, 1990–2024,
   unit HSO and multiplier 0. All observations must be unflagged with empty
   notes for this version. Round to three decimal places in TJ. Compare EIA
   primary consumption with supply using the supply denominator. In 2024
   EIA is 8.487% higher. Final energy measures a different stage.
5. Check the 124 rows against the CSV hash in the notes and place the CSV and
   unchanged notes in an empty staging directory. To rebuild in a fresh checkout
   without that version, run the following from the repository root.

```sh
python3 -B scripts/enso.py --build us-history-1.0.0 --from-data "$STAGE"
python3 -B -m unittest discover -s tests -v
```

## Energy balances

[Energy metabolism](https://github.com/serroba/histeclipse/issues/2564) uses the viewer's
annual totals and population. Load one reporting area from Earth only when the reader
asks for its breakdown. Keep both the map and the country's history usable without Earth.

1. In the viewer's `data-pipeline`, rebuild from the reviewed private archive with
   `uv run histeclipse-pipeline energy-detail --out "$stage"`. Use a fresh absolute path
   outside the public site. Preserve the original UNdata and United Nations Statistics
   Division credit under the [UNdata terms](https://data.un.org/Host.aspx?Content=UNdataUse)
   and [database notice](https://data.un.org/_Docs/Energy_Statistics_Database_notes_UNdata.pdf#page=4).
2. Run `python3 -B scripts/enso.py --build energy-1.2.0 --from-data "$stage"` in this repository
   to reproduce 1.2.0. Every revision needs a new version. The pipeline's manifest becomes
   `energy.json` with source checksums, observation counts and reconciliation results. The
   Earth manifest pins that file and all 218 area files individually.
3. Verify Pages from the viewer origin before pinning. Compare the manifest, audit header
   and area bytes. Roll back with the previous viewer pin. Keep old releases available.

Each area uses its three-digit UN reporting code. Annual `tj` entries begin at `first`.
A missing series or null value means unavailable. The `estimates` and `notes` use calendar
year labels. Energy Balances XML was marked as a test message, so the pipeline checks
every value and flag against the CSV export. Electricity generation comes separately
from the Energy Statistics Database. The signed plant entries measure transformation
in the balance. Household use is part of the other sector. Never sum sector and carrier totals.

[Release 1.2.0](docs/releases/energy-1.2.0/manifest.json) extends the supply and conversion
accounts to all reporting areas where measured. Each transaction in `energy.json` has
its own global query, XML and CSV checksums and observation count under `inputs`.
Compare every previously published series, including notes and estimates, with 1.1.0.
Keep reported totals even when some components are missing or the figures differ.
Never fill gaps with a zero or assign a residual to a fuel or sector.

[Release 1.1.0](docs/releases/energy-1.1.0/manifest.json) added 31 signed supply and conversion
series for Denmark (208). The other 217 country files match 1.0.0. The
`denmark` entry in `energy.json` records the national query, source hashes, number
of observations in the complete export and counts for each selected transaction.
For each Danish year, test supply against production, trade, international bunkers and stock
changes. Subtract the statistical difference, add signed transfers, transformation,
own use and losses, then subtract non-energy use to reach final energy. Allow for
rounding to 0.001 TJ. Combined heat and power is part of total conversion. A missing
fuel entry must remain a gap. Keep [1.0.0](docs/releases/energy-1.0.0/manifest.json)
for readers using the earlier viewer.
