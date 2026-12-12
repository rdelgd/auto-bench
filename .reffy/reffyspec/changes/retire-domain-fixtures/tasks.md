## 1. Library
- [x] 1.1 Remove `lasm_core.fixtures` and `AutomotiveDomain`; make `BusinessContext["domain"]` a string and re-render the v1 schemas
- [x] 1.2 Bump `lasm-core` to 0.10.0

## 2. Tests
- [x] 2.1 Move the two episodes into `tests/lasm_examples/`, translated to a fictional lending library, and check that their evaluations equal the old ones translated
- [x] 2.2 Retire `tests/corpus/`, `tests/test_parity.py` and `tests/corpus_support.py`; drive the interchange tests from the examples and invalid variants of them
- [x] 2.3 Add planted-fault tests for every line the corpus alone covered, and confirm branch coverage equals 0.9.0's
- [x] 2.4 Run the Pyodide check on the built wheel

## 3. Documentation
- [x] 3.1 README, API inventory, migration guide and `project.md` describe a generic `lasm_core`
- [x] 3.2 Remove the Servco passages from the status page and design artifact (nuveris 039 items 1 and 2)
- [ ] 3.3 Update the capability's purpose at archive: drop "the automotive workbench"

## 4. Release
- [ ] 4.1 Tag `v0.10.0` (human-only) and announce it to nuveris, paseo-core, in-vitro-patching and Logical Assembly
