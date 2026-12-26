# Publishing Histeclipse Earth

Read [the storage epic](https://github.com/serroba/histeclipse/issues/1996), [Earth tasks](https://github.com/serroba/histeclipse/issues/1900) and [the viewer handoff](https://github.com/serroba/histeclipse/blob/main/docs/scientific-providers.md) before importing data. Update these notes and the epic after each rollout.

## Before adding a dataset

Use [the viewer's placement guide](https://github.com/serroba/histeclipse/blob/main/docs/scientific-providers.md#choosing-where-data-lives). For new data, recommend a repository for each part. If the user has not already specified or approved the destination, ask once for confirmation before importing or publishing. Give estimated bytes including old versions, requests and transfer per visit and per month, rights and fallback.

Keep common numbers, navigation, indexes and coarse maps in the Cloudflare-fronted viewer. Send optional Earth detail here on demand via GitHub Pages. Space data belongs with [Universe](https://github.com/serroba/histeclipse-universe). Keep raw inputs in the archive. Check [Pages bandwidth and site limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) separately for each site. Direct requests here bypass Cloudflare. Avoid bulk prefetch and never enable metered services or overages without explicit approval and a spending limit.

- This repository serves derived files. The [viewer](https://github.com/serroba/histeclipse) owns the pipeline, registry, catalogue, URL pins and UI. Keep raw downloads outside both repositories.
- NOAA ENSO, IAP currents, level 4 terrain, gas flares, oil and gas wells, mined land, mines' outlines, dams, night lights, fertiliser, built-up land, groundwater, land water, ocean acidity, heat and work and the simulated Moon-forming impact have independent releases. See [the publisher guide](README.md). Never edit an existing release, remove old objects or recopy unchanged PNGs or WebPs.
- **Hold IAP v4.2 temperature**, including the ENSO equatorial section and deep maps. The currents licence covers currents only. Require evidence covering the exact anomaly archives and dates before any public push. See [the v4.2 record](https://msdc.qdio.ac.cn/data/metadata-special-detail?id=1746836580808540162&otherId=1746836581001478146).
- **Terrain** — Publish only the sparse level 4 using [the relief instructions](README.md#terrain). The viewer keeps its manifest and complete levels 2 and 3. Test a direct close-up with Earth offline before updating the viewer. Preserve missing coordinates, lossless WebP pixels, two-cell overlaps and the longitude wrap.
- **Gas flares** are CC BY-NC 4.0. Keep the credit, the licence and the list of changes in the file and on the landing page. See [the flare instructions](README.md#gas-flares).
- **Oil and gas wells** are CC BY 4.0. Keep the credit and the list of changes in the file and on the landing page, and the undated wells apart from the dated. See [the well instructions](README.md#oil-and-gas-wells).
- **Mined land** and **mines' outlines** are CC BY-SA 4.0, as part of its outlines are: anything made from the files must be shared under the same terms. Keep the credit, the licence and the list of changes in the file and on the landing page. See [the mined land instructions](README.md#mined-land).
- **Dams** are CC BY 4.0. Keep the credit and the list of changes in the file and on the landing page, and the dams with a building year, those only known to stand by one and those with neither apart. See [the dam instructions](README.md#dams).
- **Night lights** are CC BY 4.0. Keep the credit and the list of changes in the file and on the landing page, and say there which years stop short in the north. See [the night light instructions](README.md#night-lights).
- **Fertiliser** is CC BY 3.0. Keep the credit and the list of changes in the file and on the landing page. Keep the source's years before 1961 out: they repeat the 1961 map made smaller. See [the fertiliser instructions](README.md#fertiliser).
- **Built-up land** is CC BY 4.0. Keep the credit and the list of changes in the file and on the landing page, and say there that what was built before 2000 can show years late. See [the built-up land instructions](README.md#built-up-land).
- **Groundwater** is CC BY 4.0. Keep the credit and the list of changes in the file and on the landing page, and say there that most wells are in North America. See [the groundwater instructions](README.md#groundwater).
- **Land water** is CC BY 4.0. Keep the credit and the list of changes in the file and on the landing page, and say there that the maps tell regions apart, not towns. Keep 2017 and 2018 out: no satellite flew for much of them. See [the land water instructions](README.md#land-water).
- **Ocean acidity** is CC0 1.0. Credit it all the same, in the file and on the landing page, and say there that the maps are estimates between measurements. Keep 1982 out: the source has no January for it. See [the ocean acidity instructions](README.md#ocean-acidity).
- **Heat and work** is CC BY 4.0. Keep the credit and the list of changes in the file and on the landing page, and say there that the hours are for heavy work in the shade without cooling, and the world's totals for today's population. See [the heat and work instructions](README.md#heat-and-work).
- **The Moon-forming impact** is Histeclipse's own simulation. Keep the papers it follows in the credit, and what it leaves out in the file and on the landing page. See [the impact instructions](README.md#the-moon-forming-impact).
- Run `python3 -B scripts/enso.py` and `python3 -B -m unittest discover -s tests -v`. Report site size including old releases. Earth warns at 550 MB and fails above 750 MB.
- Merge the Earth PR after verification. Wait for Pages, check CORS and byte equality from the viewer origin, then open the viewer pin PR. Test failed requests, retry, mobile and rollback before removing bundled files. The existing Earth release path needs no Cloudflare change.

## Before changing transfer volume

Read [the bandwidth monitor](README.md#bandwidth-monitoring). Check both the daily level 4 terrain close-up sample and observed `bandwidth.site = earth` demand. Include the dates, coverage and estimated 30-day change in the PR. Investigate a failed sample or a forecast of 75 GB per site before expanding. Reduce prefetch or detail and preserve fallback. Never treat absent readings as unused capacity.

## Storage checks for every PR

Read [the PR storage report](README.md#pr-storage-report) in the **Verify and publish** run summary. Earth warns above 550,000,000 bytes and fails above 750,000,000. Count shared objects once. Publishing a correction should add only new objects and metadata. Check the change against the base, largest folders and remaining space. Review growth over 10 MB or growing collections with the maintainer. If the base cannot be measured, fix the comparison before merging. Never remove published releases or raise the budget to pass CI. Keep `scripts/pages_report.py` and its tests aligned with Earth, Universe and the viewer's `.github/scripts/`.
