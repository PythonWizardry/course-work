import { Paper, Table } from '@mantine/core';

import type { StudentGrade } from '../../api/types.ts';
import { ASSESSMENT_LABELS } from '../../components/assessmentTypes.ts';
import { GradeStateBadge } from '../../components/GradeStateBadge.tsx';

/** The student's grades, read-only. Fixed column widths, so the tables of several semesters line up. */
export function GradesTable({ grades }: { grades: StudentGrade[] }) {
  return (
    <Paper withBorder radius="lg">
      <Table.ScrollContainer type="native" minWidth={860}>
        <Table layout="fixed" highlightOnHover verticalSpacing="sm" horizontalSpacing="md">
          <Table.Thead>
            <Table.Tr>
              <Table.Th w="26%">Subject</Table.Th>
              <Table.Th w="21%">Teacher</Table.Th>
              <Table.Th>Type</Table.Th>
              <Table.Th>Credits</Table.Th>
              <Table.Th>Attempt</Table.Th>
              <Table.Th>Score</Table.Th>
              <Table.Th w="16%">State</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {grades.map((grade) => (
              <Table.Tr key={grade.id}>
                <Table.Td fw={600}>{grade.subject_name}</Table.Td>
                <Table.Td>{grade.teacher_name}</Table.Td>
                <Table.Td>{ASSESSMENT_LABELS[grade.type]}</Table.Td>
                <Table.Td>{grade.ects_credits.toFixed(1)}</Table.Td>
                <Table.Td>{grade.status === 'NOT_GRADED' ? '—' : grade.attempt}</Table.Td>
                <Table.Td>{grade.score ?? '—'}</Table.Td>
                <Table.Td>
                  <GradeStateBadge status={grade.status} />
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Table.ScrollContainer>
    </Paper>
  );
}
