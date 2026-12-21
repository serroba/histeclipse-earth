# Publishing Histeclipse Earth

Read [the storage epic](https://github.com/serroba/histeclipse/issues/1996), [Earth tasks](https://github.com/serroba/histeclipse/issues/1900) and [the viewer handoff](https://github.com/serroba/histeclipse/blob/main/docs/scientific-providers.md) before importing data. Update these notes and the epic after each rollout.

- This repository serves derived files. The [viewer](https://github.com/serroba/histeclipse) owns the pipeline, registry, catalogue, URL pins and UI. Keep raw downloads outside both repositories.
- NOAA ENSO and IAP currents have independent releases. See [the publisher guide](README.md). Never edit an existing release, remove old objects or recopy unchanged PNGs.
- **Hold IAP v4.2 temperature**, including the ENSO equatorial section and deep maps. The currents licence covers currents only. Require evidence covering the exact anomaly archives and dates before any public push. See [the v4.2 record](https://msdc.qdio.ac.cn/data/metadata-special-detail?id=1746836580808540162&otherId=1746836581001478146). The next independent candidate is optional high-resolution relief with a local fallback.
- Run `python3 -B scripts/enso.py` and `python3 -B -m unittest discover -s tests -v`. Report site size including old releases. Earth warns at 550 MB and fails above 750 MB.
- Merge the Earth PR after verification. Wait for Pages, check CORS and byte equality from the viewer origin, then open the viewer pin PR. Test failed requests, retry, mobile and rollback before removing bundled files. The existing Earth release path needs no Cloudflare change.
