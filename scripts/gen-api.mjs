// Spec 02 task 3: TypeScript types for the backend API.
//
//   node scripts/gen-api.mjs          write src/types/api.gen.ts
//   node scripts/gen-api.mjs --check  fail (exit 1) when the committed file is out of date
//
// Path: `manage.py spectacular` writes the OpenAPI schema, `openapi-typescript` turns it into types.
// The Python used is $GEN_API_PYTHON (default "python"); the settings are config.settings.test, which
// needs no database or Redis to build the schema.
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(fileURLToPath(new URL("..", import.meta.url)));
const target = join(root, "src/types/api.gen.ts");
const check = process.argv.includes("--check");

function run(cmd, args, options = {}) {
  const out = spawnSync(cmd, args, { encoding: "utf8", ...options });
  if (out.status !== 0) {
    process.stderr.write(`${cmd} ${args.join(" ")} failed\n${out.stderr ?? ""}`);
    process.exit(out.status ?? 1);
  }
  return out;
}

const work = mkdtempSync(join(tmpdir(), "gen-api-"));
try {
  const schema = join(work, "schema.yml");
  const python = process.env.GEN_API_PYTHON || "python";
  // Schema warnings and errors for undocumented views go to stderr; they are tracked by backend CI.
  run(python, ["manage.py", "spectacular", "--file", schema, "--settings=config.settings.test"], {
    cwd: join(root, "backend"),
    env: { SECRET_KEY: "gen-api-not-a-secret", ...process.env },
  });
  const generated = join(work, "api.gen.ts");
  run(join(root, "node_modules/.bin/openapi-typescript"), [schema, "--output", generated], {
    cwd: root,
  });
  const next = readFileSync(generated, "utf8");
  if (check) {
    let current = "";
    try {
      current = readFileSync(target, "utf8");
    } catch {
      /* missing file counts as stale */
    }
    if (current !== next) {
      process.stderr.write("src/types/api.gen.ts is stale. Run `npm run gen:api` and commit it.\n");
      process.exit(1);
    }
    process.stdout.write("src/types/api.gen.ts is up to date.\n");
  } else {
    writeFileSync(target, next);
    process.stdout.write(`wrote ${target}\n`);
  }
} finally {
  rmSync(work, { recursive: true, force: true });
}
