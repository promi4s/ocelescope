import type { SVGProps } from "react";

type Author = {
  name: string;
  link?: string;
};

export type ModuleDefinition = {
  name: string;
  label: string;
  authors: Author[];
  description: string;
  routes: ModuleRouteDefinition[];
  icon?: React.ComponentType<SVGProps<SVGSVGElement>>;
};

export type ModuleRouteDefinition = {
  name: string;
  label: string;
  /** Only reachable while the current log is an OCEL. */
  requiresOcel?: boolean;
  /** Only reachable while the current log has one of these formats, e.g. `["sensor"]`. */
  requiresLog?: string[];
  component: React.ComponentType;
};

export type OcelescopeConfig = {
  modules?: readonly ModuleDefinition[];
  navbarGroups?: {
    title?: string;
    modulesNames: string[];
  }[];
};

export const defineModule = (def: ModuleDefinition) => def;

export const defineModuleRoute = (def: ModuleRouteDefinition) => def;
