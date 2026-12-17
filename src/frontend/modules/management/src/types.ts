import type { ArtifactApiKind, ArtifactFormat } from "@ocelescope/api-base";

export type ArtifactRow = {
  id: string;
  kind: ArtifactApiKind;
  name: string;
  types: string[];
  formats: ArtifactFormat[];
  createdAt: string;
  isFiltered?: boolean;
  isUploading?: boolean;
};
