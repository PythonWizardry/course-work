import { Paper, Table, Text } from '@mantine/core';
import type { ReactNode } from 'react';

import type { GradeStatus, Report } from '../../api/types.ts';
import { GradeStateBadge } from '../../components/GradeStateBadge.tsx';

/** "students_with_debts" -> "Students with debts" */
function columnLabel(column: string): string {
  const words = column.replaceAll('_', ' ');
  return words[0].toUpperCase() + words.slice(1);
}

function cell(column: string, value: string | number | null): ReactNode {
  if (value === null) {
    return '—';
  }
  if (column === 'state') {
    return <GradeStateBadge status={value as GradeStatus} />;
  }
  if (typeof value === 'number' && column.startsWith('average')) {
    return value.toFixed(2);
  }
  return value;
}

/** Any report as a table: the columns come from the backend, so a new report needs no new table. */
export function ReportTable({ report }: { report: Report }) {
  return (
    <Paper withBorder radius="lg">
      <Table.ScrollContainer type="native" minWidth={860}>
        <Table highlightOnHover verticalSpacing="sm" horizontalSpacing="md">
          <Table.Thead>
            <Table.Tr>
              {report.columns.map((column) => (
                <Table.Th key={column}>{columnLabel(column)}</Table.Th>
              ))}
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {report.rows.map((row, index) => (
              // Report rows have no id; they are never reordered on the page, so the index is safe.
              <Table.Tr key={index}>
                {report.columns.map((column) => (
                  <Table.Td key={column}>{cell(column, row[column])}</Table.Td>
                ))}
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Table.ScrollContainer>
      {report.rows.length === 0 && (
        <Text c="dimmed" p="md">
          Nothing to show for this choice.
        </Text>
      )}
    </Paper>
  );
}
