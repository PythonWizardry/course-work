import { Paper, Table } from '@mantine/core';

import type { GradebookRow, Teacher } from '../../api/types.ts';
import { ASSESSMENT_LABELS } from '../../components/assessmentTypes.ts';
import { GradeStateBadge } from '../../components/GradeStateBadge.tsx';

interface GradebookSheetProps {
  rows: GradebookRow[];
  /** To show names: a row has only `teacher_id`. */
  teachers: Teacher[];
}

/**
 * One gradebook, read-only (only the assigned teacher can grade). Teacher and type are shown per row,
 * because graded rows keep the old ones when the sheet is opened again.
 */
export function GradebookSheet({ rows, teachers }: GradebookSheetProps) {
  const teacherNames = new Map(teachers.map((teacher) => [teacher.id, teacher.full_name]));

  return (
    <Paper withBorder radius="lg">
      <Table.ScrollContainer type="native" minWidth={720}>
        <Table highlightOnHover verticalSpacing="sm" horizontalSpacing="md">
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Student</Table.Th>
              <Table.Th>Record book</Table.Th>
              <Table.Th>Teacher</Table.Th>
              <Table.Th>Type</Table.Th>
              <Table.Th>Score</Table.Th>
              <Table.Th>State</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {rows.map((row) => (
              <Table.Tr key={row.id}>
                <Table.Td fw={600}>{row.student_name}</Table.Td>
                <Table.Td>{row.record_book_no}</Table.Td>
                <Table.Td>{teacherNames.get(row.teacher_id) ?? '—'}</Table.Td>
                <Table.Td>{ASSESSMENT_LABELS[row.type]}</Table.Td>
                <Table.Td>{row.score ?? '—'}</Table.Td>
                <Table.Td>
                  <GradeStateBadge status={row.status} />
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Table.ScrollContainer>
    </Paper>
  );
}
