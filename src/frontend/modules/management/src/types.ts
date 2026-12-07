export type Entity = {
  type: "ocel" | "resource";
  entityTypeName: string;
  id: string;
  name: string;
  createdAt: string;
  isFiltered?: boolean;
  isUploading?: boolean;
  isExporting?: boolean;
};
