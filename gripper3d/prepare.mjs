// The same timeline feeds the engineering viewer and broadcast page.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
const python = process.env.PYTHON || (existsSync("../.venv/bin/python") ? ".venv/bin/python" : "python3");
const run = spawnSync(python, ["-m", "physics.integrated"], { cwd: "..", stdio: "inherit" });
if (run.error) throw run.error;
process.exitCode = run.status ?? 1;
