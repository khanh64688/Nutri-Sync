import { execFileSync } from "node:child_process";
import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import openapiTS, { astToString } from "openapi-typescript";

const repositoryRoot = fileURLToPath(new URL("../../", import.meta.url));
const output = new URL("../src/types/api.generated.ts", import.meta.url);
const schema = execFileSync(
  "uv",
  [
    "run",
    "python",
    "-c",
    "import json; from backend.app.main import app; print(json.dumps(app.openapi()))",
  ],
  { cwd: repositoryRoot, encoding: "utf8" },
);

const types = await openapiTS(JSON.parse(schema), { defaultNonNullable: false });
const source =
  "// Generated from FastAPI OpenAPI. Run npm run generate:types to update.\n" +
  astToString(types);

if (process.argv.includes("--check")) {
  if ((await readFile(output, "utf8")) !== source) {
    throw new Error("Generated API types are out of date.");
  }
} else {
  await writeFile(output, source, "utf8");
}
