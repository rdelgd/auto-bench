// Run the lasm-core test suite inside Pyodide against a built wheel.
//
//   uv build --wheel && node scripts/pyodide_check.mjs dist/lasm_core-<version>-py3-none-any.whl [--pyodide <version>]...
//
// The wheel is installed with micropip, so the suite exercises what consumers pin, not the source
// tree. Each pinned Pyodide version is installed once into the system temp directory. The first
// run needs network access for Pyodide, pytest and jsonschema. Node is needed only for this check.
import { execFileSync } from "node:child_process";
import { existsSync, realpathSync } from "node:fs";
import { createRequire } from "node:module";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

// 0.28.2 (CPython 3.13) is what the Python Workers runtime reported from inside the governance
// Durable Object on 2026-12-03; move it when Workers moves. The others keep the older and newer
// CPython lines covered.
const PINNED_PYODIDE = ["0.27.8", "0.28.2", "314.0.8"];

const repo = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const args = process.argv.slice(2);
const versions = [];
let wheel;
for (let i = 0; i < args.length; i++) {
  if (args[i] === "--pyodide") versions.push(args[++i]);
  else wheel = args[i];
}
if (!wheel || !wheel.endsWith(".whl") || !existsSync(wheel)) {
  console.error("usage: node scripts/pyodide_check.mjs <lasm_core wheel> [--pyodide <version>]...");
  process.exit(2);
}
wheel = realpathSync(wheel);

async function loadPinned(version) {
  const prefix = path.join(os.tmpdir(), `lasm-core-pyodide-${version}`);
  if (!existsSync(path.join(prefix, "node_modules", "pyodide"))) {
    execFileSync("npm", ["install", "--silent", "--no-save", "--prefix", prefix, `pyodide@${version}`], { stdio: "inherit" });
  }
  const require = createRequire(path.join(prefix, "package.json"));
  return require("pyodide").loadPyodide();
}

async function check(version) {
  const py = await loadPinned(version);
  py.setStdout({ batched: (line) => console.log(line) });
  py.setStderr({ batched: (line) => console.error(line) });
  for (const [mount, root] of [["/repo", repo], ["/wheels", path.dirname(wheel)]]) {
    py.FS.mkdirTree(mount);
    py.FS.mount(py.FS.filesystems.NODEFS, { root }, mount);
  }
  await py.loadPackage(["micropip", "pytest"], { messageCallback: () => {} });
  await py.pyimport("micropip").install([`emfs:/wheels/${path.basename(wheel)}`, "jsonschema"]);
  // Tests must import the installed wheel; /repo/src is never put on the path.
  return py.runPython(`
import os, sys, pytest, lasm_core
print(f"pyodide ${version}, python {sys.version.split()[0]}, platform {sys.platform}, lasm_core from {lasm_core.__file__}")
assert not lasm_core.__file__.startswith("/repo/"), "lasm_core was imported from the source tree, not the wheel"
os.chdir("/tmp")
int(pytest.main(["-q", "-p", "no:cacheprovider", "--rootdir=/repo", "-c", "/repo/pyproject.toml", "/repo/tests"]))
`);
}

if (versions.length === 1) {
  process.exit(await check(versions[0]));
}
// Two Pyodide versions cannot load in one Node process, so each runs in its own.
const results = [];
for (const version of versions.length ? versions : PINNED_PYODIDE) {
  try {
    execFileSync(process.execPath, [fileURLToPath(import.meta.url), wheel, "--pyodide", version], { stdio: "inherit" });
    results.push([version, "passed"]);
  } catch (error) {
    results.push([version, `failed (exit ${error.status})`]);
  }
}
for (const [version, outcome] of results) console.log(`pyodide ${version}: ${outcome}`);
process.exit(results.every(([, outcome]) => outcome === "passed") ? 0 : 1);
