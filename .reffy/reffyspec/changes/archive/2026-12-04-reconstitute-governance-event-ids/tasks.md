## 1. Build
- [x] 1.1 Add the three pure id functions and export them.
- [x] 1.2 Record governance events in the in-process subject with these ids. `governance-ledger` passes 11 of 11 in process and over HTTP.

## 2. Release
- [x] 2.1 `pytest`, `mypy`, the schema check and the Pyodide check pass (771 on CPython; 769 passed and 2 skipped on Pyodide 0.27.8, 0.28.2 and 314.0.8).
- [x] 2.2 Tag `v0.8.0` and tell nuveris. (Commit `040024d`, pushed and checked by a clean install. Message 016.)
