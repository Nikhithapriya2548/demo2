import RefreshIcon from "@mui/icons-material/Refresh";
import {
  Box,
  FormControl,
  IconButton,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TextField,
  Tooltip,
} from "@mui/material";
import { useMemo, useState } from "react";
import { fetchReports } from "../api/resources";
import PageHeader from "../components/common/PageHeader";
import PageState from "../components/common/PageState";
import StatusChip from "../components/common/StatusChip";
import { useAsyncData } from "../hooks/useAsyncData";
import type { ReportType } from "../types";

const REPORT_TYPES: ReportType[] = [
  "production_summary",
  "quality",
  "simulation",
  "efficiency",
  "daily",
];

export default function ReportsPage() {
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState<ReportType | "">("");

  const queryKey = useMemo(
    () => [page, rowsPerPage, search, typeFilter],
    [page, rowsPerPage, search, typeFilter],
  );

  const { data, loading, error, refetch } = useAsyncData(
    () =>
      fetchReports({
        skip: page * rowsPerPage,
        limit: rowsPerPage,
        search: search || undefined,
        report_type: typeFilter || undefined,
      }),
    queryKey,
  );

  const reports = data?.items ?? [];

  return (
    <>
      <PageHeader
        title="Reports"
        subtitle="Production, quality, and simulation reports"
        action={
          <Tooltip title="Refresh">
            <IconButton onClick={refetch}>
              <RefreshIcon />
            </IconButton>
          </Tooltip>
        }
      />

      <Paper sx={{ p: 2, mb: 2 }}>
        <Box
          sx={{
            display: "flex",
            flexDirection: { xs: "column", sm: "row" },
            gap: 2,
          }}
        >
          <TextField
            label="Search title"
            size="small"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(0);
            }}
            sx={{ minWidth: { sm: 220 } }}
          />
          <FormControl size="small" sx={{ minWidth: 180 }}>
            <InputLabel>Report Type</InputLabel>
            <Select
              label="Report Type"
              value={typeFilter}
              onChange={(e) => {
                setTypeFilter(e.target.value as ReportType | "");
                setPage(0);
              }}
            >
              <MenuItem value="">All</MenuItem>
              {REPORT_TYPES.map((type) => (
                <MenuItem key={type} value={type}>
                  {type.replace(/_/g, " ")}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Box>
      </Paper>

      <PageState loading={loading} error={error} empty={!loading && reports.length === 0}>
        <TableContainer component={Paper} sx={{ overflowX: "auto" }}>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Title</TableCell>
                <TableCell>Type</TableCell>
                <TableCell>Summary</TableCell>
                <TableCell>Generated</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {reports.map((report) => (
                <TableRow key={report.id} hover>
                  <TableCell>{report.title}</TableCell>
                  <TableCell>
                    <StatusChip status={report.report_type} variant="order" />
                  </TableCell>
                  <TableCell sx={{ maxWidth: 320 }}>
                    {report.summary ?? "—"}
                  </TableCell>
                  <TableCell>
                    {new Date(report.generated_at).toLocaleString()}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <TablePagination
            component="div"
            count={data?.total ?? 0}
            page={page}
            onPageChange={(_, newPage) => setPage(newPage)}
            rowsPerPage={rowsPerPage}
            onRowsPerPageChange={(e) => {
              setRowsPerPage(parseInt(e.target.value, 10));
              setPage(0);
            }}
            rowsPerPageOptions={[5, 10, 25]}
          />
        </TableContainer>
      </PageState>
    </>
  );
}
