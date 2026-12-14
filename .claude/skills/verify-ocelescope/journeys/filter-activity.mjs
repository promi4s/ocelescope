import { importDefaultOcel, navTo } from "./lib.mjs";

export default async ({ page, base, shot, log, api }) => {
  await importDefaultOcel(page, base, "Order Management");

  await navTo(page, "Log Overview", "logOverview");
  const events = page.getByRole("row", { name: /^Events:/ }).getByRole("cell");
  await events
    .filter({ hasText: "21,008 of 11 activities" })
    .waitFor({ timeout: 60000 });
  await shot("overview-before");

  await navTo(page, "Log Filter", "filter");
  await page.getByRole("button", { name: /^Activity Keeps only/ }).click();
  await page.getByRole("option", { name: "place order 2,000" }).click();
  await page.getByRole("option", { name: "pay order 2,000" }).click();
  await page.getByText("place order, pay order").waitFor();
  await shot("pipeline-draft");

  const apply = page
    .getByRole("button")
    .filter({ has: page.locator("svg.lucide-check") });
  await apply.click();
  await apply.waitFor({ state: "detached", timeout: 60000 }).catch(() => {});
  await shot("pipeline-applied");

  await navTo(page, "Log Overview", "logOverview");
  await events
    .filter({ hasText: "4,000 of 2 activities" })
    .waitFor({ timeout: 60000 });
  await shot("overview-after");

  const ocels = (await api("/modules/ocel/v1/ocels")).json();
  const om = ocels.find((o) => o.name === "Order Management");
  if (!om?.filter_applied)
    throw new Error(
      `backend does not report filter_applied: ${JSON.stringify(om)}`,
    );
  log(`backend filter_applied=true for ${om.id}`);

  await page.reload();
  await events
    .filter({ hasText: "4,000 of 2 activities" })
    .waitFor({ timeout: 60000 });
  await shot("overview-after-reload");
};
