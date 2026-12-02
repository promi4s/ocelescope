import { useCurrentOcel } from "../../../hooks/useCurrentOCEL";

export const useOcelId = (ocelId: string | undefined) => {
  const current = useCurrentOcel();
  return ocelId ?? current.id;
};
