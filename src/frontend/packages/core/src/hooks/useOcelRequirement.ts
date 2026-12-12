import { useGetOcels } from "@ocelescope/api-base";
import type { ModuleRouteDefinition } from "../lib/config";
import useCurrentOcelStore from "../store/currentOcelStore";

export const useOcelRequirement = () => {
  const { data: ocels, isPending } = useGetOcels();
  const ocelId = useCurrentOcelStore(({ ocelId }) => ocelId);
  const selected = ocels?.find(({ id }) => id === ocelId);

  const meetsRequirement = (
    requirement: ModuleRouteDefinition["requiresOcel"],
  ) => {
    if (Array.isArray(requirement)) {
      return (
        !!selected &&
        requirement.every((name) => selected.extensions.includes(name))
      );
    }
    return !requirement || (ocels?.length ?? 0) > 0;
  };

  return { meetsRequirement, isPending };
};
