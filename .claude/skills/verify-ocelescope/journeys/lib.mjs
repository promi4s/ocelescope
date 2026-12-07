export const importDefaultOcel = async (page, base, name) => {
  await page.goto(`${base}/management`);
  await page
    .getByRole("main")
    .getByText(name, { exact: true })
    .click({ timeout: 60000 });
  await page
    .getByRole("row", { name: new RegExp(`^${name} .* OCEL$`) })
    .waitFor({ timeout: 120000 });
};

export const navTo = async (page, linkName, path) => {
  await page
    .getByRole("navigation")
    .getByRole("link", { name: linkName, exact: true })
    .click();
  await page.waitForURL(`**/${path}**`, { timeout: 60000 });
};

export const rowMenu = (page, name) =>
  page
    .getByRole("row", { name: new RegExp(`^${name} .* OCEL$`) })
    .locator('button[aria-haspopup="menu"]');
