import { api } from './client.ts';
import type { Report, ReportFilters, ReportType } from './types.ts';

export async function getReport(type: ReportType, filters: ReportFilters): Promise<Report> {
  const { data } = await api.get<Report>(`/reports/${type}`, { params: filters });
  return data;
}

/** The same report as a CSV file. A Blob keeps the bytes as they are, with the BOM that Excel needs. */
export async function getReportCsv(type: ReportType, filters: ReportFilters): Promise<Blob> {
  const { data } = await api.get<Blob>(`/reports/${type}`, {
    params: { ...filters, format: 'csv' },
    responseType: 'blob',
  });
  return data;
}
