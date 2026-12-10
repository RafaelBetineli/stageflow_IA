import { createRequire } from "node:module";
import { copyFile } from "node:fs/promises";
import { resolve } from "node:path";

const require = createRequire(import.meta.url);
const modules = process.env.STAGEFLOW_NODE_MODULES;
const { build } = require(modules ? resolve(modules, "esbuild") : "esbuild");

await build({
  entryPoints: ["app.jsx"],
  bundle: true,
  format: "esm",
  minify: true,
  outdir: "dist",
  nodePaths: modules ? [modules] : [],
  define: { "process.env.NODE_ENV": '"production"' },
});
await copyFile("index.html", "dist/index.html");
