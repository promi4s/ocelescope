import { DataTable, type DataTableColumn } from "mantine-datatable";
import { useMemo, useState } from "react";
import dayjs, { formatDate, formatDateTime } from "../../../util/dayjs";
import type { VisualizationProps } from "..";

export const formatCell = (
  value: any,
  dataType?: "string" | "number" | "boolean" | "date" | "datetime",
) => {
  if (value == null) return "";

  switch (dataType) {
    case "boolean":
      return value ? "✅" : "❌";

    case "date":
      return dayjs(value).isValid() ? formatDate(value) : String(value);

    case "datetime":
      return dayjs(value).isValid() ? formatDateTime(value) : String(value);

    default:
      return String(value);
  }
};
const PAGE_SIZES = [20, 50, 75] as const;

const TableView = ({ visualization }: VisualizationProps<"table">) => {
  const [pageSize, setPageSize] = useState<number>(PAGE_SIZES[0]);

  const columns: DataTableColumn[] = useMemo(
    () =>
      visualization.columns.map((col) => ({
        accessor: col.id,
        title: col.label ?? col.id,
        render: (record) => formatCell(record[col.id], col.data_type),
      })),
    [visualization.columns],
  );
  const [page, setPage] = useState(1);
  const records = useMemo(() => {
    const from = (page - 1) * pageSize;
    return visualization.rows.slice(from, from + pageSize);
  }, [page, pageSize, visualization.rows]);

  const paginationProps =
    visualization.rows.length > PAGE_SIZES[0]
      ? {
          totalRecords: visualization.rows.length,
          recordsPerPage: pageSize,
          onPageChange: (p: number) => setPage(p),
          page,
          recordsPerPageOptions: [...PAGE_SIZES],
          onRecordsPerPageChange: (newPageSize: number) => {
            setPageSize(newPageSize);
            setPage(1);
          },
        }
      : {};

  return (
    <DataTable
      records={records}
      columns={columns}
      withTableBorder
      withColumnBorders
      withRowBorders
      {...paginationProps}
    />
  );
};

export default TableView;
