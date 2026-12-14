import { readFileSync } from "node:fs";

const catalog = JSON.parse(
  readFileSync(new URL("./catalog.json", import.meta.url), "utf8"),
);

export const hooks = {
  updateConfig(config) {
    config.catalogs ??= {};
    config.catalogs.default = { ...config.catalogs.default, ...catalog };
    return config;
  },
};
