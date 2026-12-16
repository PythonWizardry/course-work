import { Alert, Button, Loader, Paper, Select, SimpleGrid, Table, Text, Title } from '@mantine/core';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { getErrorMessage } from '../../api/client.ts';
import { getMyGradebookRows } from '../../api/grades.ts';
import type { TeacherGrade } from '../../api/types.ts';
import { ASSESSMENT_LABELS } from '../../components/assessmentTypes.ts';
import { GradeStateBadge } from '../../components/GradeStateBadge.tsx';
import { GradeFormModal } from './GradeFormModal.tsx';

interface Option {
  value: number;
  label: string;
}

/** One dropdown option per different value, sorted by label. */
function uniqueOptions(rows: TeacherGrade[], toOption: (row: TeacherGrade) => Option): Option[] {
  const byValue = new Map(rows.map(toOption).map((option) => [option.value, option]));
  return [...byValue.values()].sort((a, b) => a.label.localeCompare(b.label, undefined, { numeric: true }));
}

/** The picked value while it is still one of the options, otherwise the fallback. */
function validChoice(picked: number | null, options: Option[], fallback: Option | undefined): number | null {
  return options.some((option) => option.value === picked) ? picked : (fallback?.value ?? null);
}

export function GradebookPage() {
  const rowsQuery = useQuery({ queryKey: ['grades', 'teacher'], queryFn: getMyGradebookRows });
  const [pickedGroup, setPickedGroup] = useState<number | null>(null);
  const [pickedSubject, setPickedSubject] = useState<number | null>(null);
  const [pickedSemester, setPickedSemester] = useState<number | null>(null);
  const [grading, setGrading] = useState<TeacherGrade | null>(null);

  // Each dropdown offers only what is left after the previous one, so every combination is a real gradebook.
  const myRows = rowsQuery.data ?? [];
  const groupOptions = uniqueOptions(myRows, (row) => ({ value: row.group_id, label: row.group_name }));
  const groupId = validChoice(pickedGroup, groupOptions, groupOptions[0]);

  const groupRows = myRows.filter((row) => row.group_id === groupId);
  const subjectOptions = uniqueOptions(groupRows, (row) => ({ value: row.subject_id, label: row.subject_name }));
  const subjectId = validChoice(pickedSubject, subjectOptions, subjectOptions[0]);

  const subjectRows = groupRows.filter((row) => row.subject_id === subjectId);
  const semesterOptions = uniqueOptions(subjectRows, (row) => ({
    value: row.semester,
    label: `Semester ${row.semester}`,
  }));
  // The latest semester is the one being graded now.
  const semester = validChoice(pickedSemester, semesterOptions, semesterOptions.at(-1));

  const rows = subjectRows.filter((row) => row.semester === semester);
  const ungradedCount = rows.filter((row) => row.status === 'NOT_GRADED').length;

  return (
    <>
      <Title order={1} fz={28} mb="lg">
        Gradebook
      </Title>

      {rowsQuery.isPending && <Loader />}
      {rowsQuery.isError && (
        <Alert color="red" title="Could not load the gradebook">
          {getErrorMessage(rowsQuery.error)}
        </Alert>
      )}
      {rowsQuery.isSuccess && myRows.length === 0 && (
        <Text c="dimmed">You have no gradebooks yet. The dean's office opens them.</Text>
      )}

      {rows.length > 0 && (
        <>
          <Paper withBorder radius="lg" p="lg" mb="lg">
            <SimpleGrid cols={{ base: 1, sm: 3 }}>
              <Select
                label="Group"
                data={groupOptions}
                value={groupId}
                onChange={setPickedGroup}
                allowDeselect={false}
              />
              <Select
                label="Subject"
                data={subjectOptions}
                value={subjectId}
                onChange={setPickedSubject}
                allowDeselect={false}
              />
              <Select
                label="Semester"
                data={semesterOptions}
                value={semester}
                onChange={setPickedSemester}
                allowDeselect={false}
              />
            </SimpleGrid>
          </Paper>

          <Text c="dimmed" mb="md">
            Students: {rows.length}, not graded yet: {ungradedCount}.
          </Text>
          <Paper withBorder radius="lg">
            <Table.ScrollContainer type="native" minWidth={800}>
              <Table highlightOnHover verticalSpacing="sm" horizontalSpacing="md">
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>Student</Table.Th>
                    <Table.Th>Record book</Table.Th>
                    <Table.Th>Type</Table.Th>
                    <Table.Th>Attempt</Table.Th>
                    <Table.Th>Score</Table.Th>
                    <Table.Th>State</Table.Th>
                    <Table.Th w={130}>Action</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {rows.map((row) => (
                    <Table.Tr key={row.id} h={69} /* same height with and without a button */>
                      <Table.Td fw={600}>{row.student_name}</Table.Td>
                      <Table.Td>{row.record_book_no}</Table.Td>
                      <Table.Td>{ASSESSMENT_LABELS[row.type]}</Table.Td>
                      <Table.Td>{row.status === 'NOT_GRADED' ? '—' : row.attempt}</Table.Td>
                      <Table.Td>{row.score ?? '—'}</Table.Td>
                      <Table.Td>
                        <GradeStateBadge status={row.status} />
                      </Table.Td>
                      <Table.Td>
                        {row.status !== 'PASSED' && (
                          <Button
                            variant="outline"
                            onClick={() => setGrading(row)}
                            aria-label={`${row.status === 'NOT_GRADED' ? 'Grade' : 'Retake'}: ${row.student_name}`}
                          >
                            {row.status === 'NOT_GRADED' ? 'Grade' : 'Retake'}
                          </Button>
                        )}
                      </Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </Table.ScrollContainer>
          </Paper>
        </>
      )}

      {grading !== null && <GradeFormModal grade={grading} onClose={() => setGrading(null)} />}
    </>
  );
}
