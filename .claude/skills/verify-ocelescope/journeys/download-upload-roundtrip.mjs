import { join } from "node:path";
import { statSync } from "node:fs";
import { importDefaultOcel, rowMenu } from "./lib.mjs";

export default async ({ page, base, shot, log, api, out }) => {
  await importDefaultOcel(page, base, "Procure-To-Payment");
  await shot("imported");

  await rowMenu(page, "Procure-To-Payment").click();
  await page.getByRole("menuitem", { name: "Download" }).hover();
  const [download] = await Promise.all([
    page.waitForEvent("download", { timeout: 120000 }),
    page.getByRole("menuitem", { name: ".json", exact: true }).click(),
  ]);
  const file = join(out, "p2p-roundtrip.json");
  await download.saveAs(file);
  log(
    `downloaded ${download.suggestedFilename()} -> ${file} (${statSync(file).size} bytes)`,
  );
  if (statSync(file).size < 1000)
    throw new Error("downloaded OCEL is suspiciously small");

  await page
    .getByRole("main")
    .locator('input[type="file"]')
    .setInputFiles(file);
  await page
    .getByRole("row", { name: /^p2p-roundtrip .* OCEL$/ })
    .waitFor({ timeout: 180000 });
  await shot("uploaded");

  const ocels = (await api("/modules/ocel/v1/ocels")).json();
  if (!ocels.some((o) => o.name === "p2p-roundtrip"))
    throw new Error("uploaded OCEL missing from session");
};
