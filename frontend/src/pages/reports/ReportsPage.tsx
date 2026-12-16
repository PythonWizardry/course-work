import { Alert, Button, Group, Loader, Paper, Select, SimpleGrid, Stack, Title } from '@mantine/core';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { getErrorMessage } from '../../api/client.ts';
import { getReport, getReportCsv } from '../../api/reports.ts';
import type { ReportFilters, ReportType } from '../../api/types.ts';
import { useAllGroups } from '../../hooks/useAllGroups.ts';
import { ReportChart } from './ReportChart.tsx';
import { ReportTable } from './ReportTable.tsx';

const REPORT_OPTIONS: { value: ReportType; label: string }[] = [
  { value: 'group-performance', label: 'Group performance' },
  { value: 'teacher-statistics', label: 'Teacher statistics' },
  { value: 'academic-debts', label: 'Academic debts' },
];
const YEAR_OPTIONS = [1, 2, 3, 4, 5, 6].map((year) => ({ value: year, label: `Year ${year}` }));
const NO_FILTERS: ReportFilters = { group_id: null, year_of_study: null };

/** The browser saves a file only through a link, so make one, click it and free the memory. */
function saveFile(file: Blob, name: string) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(file);
  link.download = name;
  link.click();
  URL.revokeObjectURL(link.href);
}

export function ReportsPage() {
  const groupsQuery = useAllGroups();
  const [type, setType] = useState<ReportType>('group-performance');
  const [pickedFilters, setPickedFilters] = useState<ReportFilters>(NO_FILTERS);

  // Teacher statistics has no filters; the picked ones are kept for the other reports.
  const hasFilters = type !== 'teacher-statistics';
  const filters = hasFilters ? pickedFilters : NO_FILTERS;

  const reportQuery = useQuery({
    queryKey: ['reports', type, filters],
    queryFn: () => getReport(type, filters),
  });

  const csvMutation = useMutation({
    mutationFn: () => getReportCsv(type, filters),
    onSuccess: (file) => saveFile(file, `${type}.csv`),
  });

  const groupOptions = (groupsQuery.data ?? [])
    .filter((group) => filters.year_of_study === null || group.year_of_study === filters.year_of_study)
    .map((group) => ({ value: group.id, label: group.name }));

  return (
    <>
      <Group justify="space-between" mb="lg">
        <Title order={1} fz={28}>
          Reports
        </Title>
        <Button loading={csvMutation.isPending} disabled={!reportQuery.isSuccess} onClick={() => csvMutation.mutate()}>
          Download CSV
        </Button>
      </Group>

      <Stack gap="lg">
        <Paper withBorder radius="lg" p="lg">
          <SimpleGrid cols={{ base: 1, sm: 3 }}>
            <Select
              label="Report"
              data={REPORT_OPTIONS}
              value={type}
              onChange={(value) => value && setType(value)}
              allowDeselect={false}
            />
            {hasFilters && (
              <>
                <Select
                  label="Year of study"
                  placeholder="All years"
                  data={YEAR_OPTIONS}
                  value={filters.year_of_study}
                  // The group may be of another year, so it is chosen again.
                  onChange={(value) => setPickedFilters({ year_of_study: value, group_id: null })}
                  clearable
                />
                <Select
                  label="Group"
                  placeholder="All groups"
                  data={groupOptions}
                  value={filters.group_id}
                  onChange={(value) => setPickedFilters({ ...pickedFilters, group_id: value })}
                  clearable
                  searchable
                />
              </>
            )}
          </SimpleGrid>
        </Paper>

        {csvMutation.isError && (
          <Alert color="red" title="Could not download the file">
            {getErrorMessage(csvMutation.error)}
          </Alert>
        )}
        {reportQuery.isPending && <Loader />}
        {reportQuery.isError && (
          <Alert color="red" title="Could not load the report">
            {getErrorMessage(reportQuery.error)}
          </Alert>
        )}
        {reportQuery.data && (
          <>
            <ReportChart type={type} rows={reportQuery.data.rows} />
            <ReportTable report={reportQuery.data} />
          </>
        )}
      </Stack>
    </>
  );
}
