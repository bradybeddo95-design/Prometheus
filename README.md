# Prometheus

District 6 crew map and field checks. NOT AN OFFICIAL FIRE DISTRICT 6 PRODUCT. For reference only.

- The website is this repository, served by GitHub Pages. Anyone with the link can view. Gate and lockbox codes are masked in everything a visitor can read; the full copies (`data/plans.bin`, the `full` half of `data/live.json`) open only with an editor code or the crew passcode.
- `store.js`: editor sign-in, decryption, shared saving and the editor list. `index.html` is built from the pre-fire app by `tools/build-index.py`; don't edit it by hand.
- `view3d.js`: opens the 3D view cleanly on phones; uses the local `three.min.js` and `OrbitControls.js` (three.js r128, MIT).
- `sw.js` and `offline.js`: keep the page, the map and every plan on the device, so the site opens without a signal. Satellite pictures are saved as they are viewed.
- `tools/sync.py` publishes plans that are in Field Checking or Complete, and merges quick edits both ways with the pre-fire app.
- `data/live.json` holds edits made here. Anything that writes it must read the newest copy first.

Never commit the passcode, the private data key (`dk`), an editor code or a GitHub key.
