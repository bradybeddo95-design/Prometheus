# Prometheus

District 6 crew map and field checks. NOT AN OFFICIAL FIRE DISTRICT 6 PRODUCT. For reference only.

- The website is this repository, served by GitHub Pages. All plan data (`data/*.bin`, `p/*.bin`) is encrypted; the crew passcode or an editor code opens it.
- `store.js`: sign-in, decryption, shared saving and the editor list. `index.html` is built from the pre-fire app by `tools/build-index.py`; don't edit it by hand.
- `tools/sync.py` publishes plans that are in Field Checking or Complete, and merges quick edits both ways with the pre-fire app.
- `data/live.bin` holds edits made here. Anything that writes it must read the newest copy first.

Never commit the passcode, an editor code or a GitHub key.
