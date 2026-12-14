#!/usr/bin/env node
import {
  mkdirSync,
  readFileSync,
  writeFileSync,
  appendFileSync,
} from "node:fs";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { basename, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [runDir, journeyPath] = process.argv.slice(2);
if (!runDir || !journeyPath) {
  console.error("usage: drive.mjs <run-dir> <journey.mjs>");
  process.exit(2);
}

const env = Object.fromEntries(
  readFileSync(join(runDir, "env"), "utf8")
    .trim()
    .split("\n")
    .map((line) => line.split(/=(.*)/s).slice(0, 2)),
);

const toolsDir =
  process.env.VERIFY_TOOLS ??
  join(homedir(), ".cache", "ocelescope-verify", "tools");
const { chromium } = createRequire(join(toolsDir, "package.json"))(
  "playwright",
);

const name = basename(journeyPath).replace(/\.m?js$/, "");
const out = join(env.EVIDENCE, name);
mkdirSync(out, { recursive: true });
const logFile = join(out, "journey.log");
writeFileSync(
  logFile,
  `run=${env.RUN_ID} rev=${env.GIT_REV} frontend=${env.FRONTEND_URL}\n`,
);
const log = (msg) => {
  appendFileSync(logFile, `${new Date().toISOString()} ${msg}\n`);
  console.log(msg);
};

let step = 0;
const browser = await chromium.launch({ headless: process.env.HEADED !== "1" });
const context = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  acceptDownloads: true,
});
const page = await context.newPage();
page.on(
  "console",
  (m) => m.type() === "error" && log(`console.error ${m.text()}`),
);
page.on("pageerror", (e) => log(`pageerror ${e.message}`));
page.on(
  "response",
  (r) =>
    r.status() >= 500 &&
    log(`http ${r.status()} ${r.request().method()} ${r.url()}`),
);

const shot = async (label) => {
  const base = join(out, `${String(++step).padStart(2, "0")}-${label}`);
  await page.screenshot({ path: `${base}.png`, fullPage: true });
  writeFileSync(`${base}.aria.yml`, await page.locator("body").ariaSnapshot());
  log(`shot ${base}.png`);
};

const api = async (path, init = {}) => {
  const sessionId = await page.evaluate(() => {
    const raw = localStorage.getItem("ocelescope-session-id");
    return raw ? JSON.parse(raw)?.state?.sessionId : null;
  });
  const res = await fetch(`${env.BACKEND_URL}${path}`, {
    ...init,
    headers: {
      ...(init.headers ?? {}),
      ...(sessionId ? { "ocelescope-session-id": sessionId } : {}),
    },
  });
  const body = await res.text();
  log(
    `api ${init.method ?? "GET"} ${path} -> ${res.status} ${body.slice(0, 300)}`,
  );
  return { status: res.status, json: () => JSON.parse(body), body };
};

const journey = (await import(pathToFileURL(resolve(journeyPath)).href))
  .default;
let code = 0;
try {
  await journey({
    page,
    context,
    env,
    shot,
    log,
    api,
    out,
    base: env.FRONTEND_URL,
  });
  log("PASS");
} catch (err) {
  code = 1;
  log(`FAIL ${err?.stack ?? err}`);
  await shot("failure").catch(() => {});
} finally {
  await browser.close();
}
process.exit(code);
