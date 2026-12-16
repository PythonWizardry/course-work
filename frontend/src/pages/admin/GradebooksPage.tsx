import { Alert, Button, Group, Loader, Paper, Select, SimpleGrid, Stack, Text, Title } from '@mantine/core';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { getErrorMessage } from '../../api/client.ts';
import { getGroupGradebook, openGradebook } from '../../api/gradebooks.ts';
import type { AssessmentType, Grade, GradebookOpen } from '../../api/types.ts';
import { ASSESSMENT_LABELS } from '../../components/assessmentTypes.ts';
import { useAllGroups } from '../../hooks/useAllGroups.ts';
import { useAllSubjects } from '../../hooks/useAllSubjects.ts';
import { useAllTeachers } from '../../hooks/useAllTeachers.ts';
import { GradebookSheet } from './GradebookSheet.tsx';

const TYPE_OPTIONS = [
  { value: 'CREDIT' as const, label: ASSESSMENT_LABELS.CREDIT },
  { value: 'EXAM' as const, label: ASSESSMENT_LABELS.EXAM },
];

/** What the admin picked. Group + subject + semester name the sheet; teacher and type are its settings. */
interface Choice {
  groupId: number | null;
  subjectId: number | null;
  semester: number | null;
  teacherId: number | null;
  type: AssessmentType | null;
}

/** What opening the sheet really did: graded rows never change, and an empty group gets no rows. */
function describeResult(grades: Grade[]): string {
  if (grades.length === 0) {
    return 'Nothing to open: this group has no students yet. Add students to it first.';
  }
  const ungraded = grades.filter((grade) => grade.status === 'NOT_GRADED').length;
  return ungraded === 0
    ? 'Nothing changed: every student is already graded.'
    : `Saved. Students the teacher can grade now: ${ungraded}.`;
}

export function GradebooksPage() {
  const queryClient = useQueryClient();
  const groupsQuery = useAllGroups();
  const subjectsQuery = useAllSubjects();
  const teachersQuery = useAllTeachers();
  const [choice, setChoice] = useState<Choice>({
    groupId: null,
    subjectId: null,
    semester: null,
    teacherId: null,
    type: null,
  });

  const { groupId, subjectId, semester } = choice;
  const groups = groupsQuery.data ?? [];
  const teachers = teachersQuery.data ?? [];
  const group = groups.find((g) => g.id === groupId) ?? null;

  const sheetQuery = useQuery({
    queryKey: ['gradebooks', groupId, subjectId],
    queryFn: () => getGroupGradebook(groupId!, subjectId!),
    enabled: groupId !== null && subjectId !== null,
  });
  // The endpoint returns all semesters of the subject; this page works with one.
  const rows = (sheetQuery.data ?? []).filter((row) => row.semester === semester);
  const ungradedCount = rows.filter((row) => row.status === 'NOT_GRADED').length;

  // An open sheet pre-fills its teacher and type, so fixing one of them does not change the other by accident.
  const currentRow = rows.find((row) => row.status === 'NOT_GRADED') ?? rows[0];
  const teacherId = choice.teacherId ?? currentRow?.teacher_id ?? null;
  const type = choice.type ?? currentRow?.type ?? null;

  const openMutation = useMutation({
    mutationFn: (body: GradebookOpen) => openGradebook(body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['gradebooks'] }),
  });

  function change(patch: Partial<Choice>) {
    setChoice({ ...choice, ...patch });
    openMutation.reset(); // the last result is about the old choice
  }

  /** Another sheet: forget the teacher and type picked for the previous one. */
  function changeSheet(patch: Partial<Choice>) {
    change({ teacherId: null, type: null, ...patch });
  }

  const sheetChosen = groupId !== null && subjectId !== null && semester !== null;
  // Until the sheet is loaded we don't know if this opens a new one or changes an existing one.
  const body: GradebookOpen | null =
    sheetChosen && sheetQuery.isSuccess && teacherId !== null && type !== null
      ? { group_id: groupId, subject_id: subjectId, semester, teacher_id: teacherId, type }
      : null;

  // Two semesters per year of study (the backend checks the same rule).
  const semesterOptions = Array.from({ length: 2 * (group?.year_of_study ?? 0) }, (_, index) => ({
    value: index + 1,
    label: `Semester ${index + 1}`,
  }));
  const loadError = groupsQuery.error ?? subjectsQuery.error ?? teachersQuery.error ?? sheetQuery.error;

  return (
    <>
      <Title order={1} fz={28} mb="lg">
        Gradebooks
      </Title>
      <Text c="dimmed" mb="md">
        Open a gradebook so that its teacher can grade the group. Choose the group, subject and semester to see whether
        it is already open.
      </Text>

      {loadError && (
        <Alert color="red" title="Could not load the data" mb="md">
          {getErrorMessage(loadError)}
        </Alert>
      )}

      <Paper withBorder radius="lg" p="lg" mb="lg">
        <Stack>
          <SimpleGrid cols={{ base: 1, sm: 3 }}>
            <Select
              label="Group"
              placeholder="Choose a group"
              data={groups.map((g) => ({ value: g.id, label: g.name }))}
              value={groupId}
              onChange={(value) => changeSheet({ groupId: value, semester: null })}
              allowDeselect={false}
              searchable
            />
            <Select
              label="Subject"
              placeholder="Choose a subject"
              data={(subjectsQuery.data ?? []).map((s) => ({ value: s.id, label: s.name }))}
              value={subjectId}
              onChange={(value) => changeSheet({ subjectId: value })}
              allowDeselect={false}
              searchable
            />
            <Select
              label="Semester"
              placeholder={group ? 'Choose a semester' : 'Choose a group first'}
              data={semesterOptions}
              value={semester}
              onChange={(value) => changeSheet({ semester: value })}
              allowDeselect={false}
              disabled={group === null}
            />
          </SimpleGrid>
          <SimpleGrid cols={{ base: 1, sm: 3 }}>
            <Select
              label="Teacher"
              placeholder="Choose a teacher"
              data={teachers.map((teacher) => ({
                value: teacher.id,
                label: teacher.is_active ? teacher.full_name : `${teacher.full_name} (inactive)`,
                disabled: !teacher.is_active, // the backend gives them no gradebooks
              }))}
              value={teacherId}
              onChange={(value) => change({ teacherId: value })}
              allowDeselect={false}
              searchable
            />
            <Select
              label="Assessment type"
              placeholder="Choose a type"
              data={TYPE_OPTIONS}
              value={type}
              onChange={(value) => change({ type: value })}
              allowDeselect={false}
            />
          </SimpleGrid>

          {openMutation.isError && (
            <Alert color="red" title="Not saved">
              {getErrorMessage(openMutation.error)}
            </Alert>
          )}
          {openMutation.isSuccess && (
            <Alert color="brand">{describeResult(openMutation.data)}</Alert>
          )}

          <Group justify="flex-end">
            <Button
              disabled={body === null}
              loading={openMutation.isPending}
              onClick={() => body && openMutation.mutate(body)}
            >
              {rows.length > 0 ? 'Update gradebook' : 'Open gradebook'}
            </Button>
          </Group>
        </Stack>
      </Paper>

      {sheetQuery.isLoading && <Loader />}
      {sheetChosen && sheetQuery.isSuccess && rows.length === 0 && !openMutation.isSuccess && (
        <Text c="dimmed">Not open yet. Choose the teacher and the type, then open it.</Text>
      )}
      {rows.length > 0 && (
        <>
          <Text c="dimmed" mb="md">
            Already open. Students: {rows.length}, not graded yet: {ungradedCount}. Updating changes the teacher and type
            of the students not graded yet, and adds students who joined the group later. Graded students stay as they
            are.
          </Text>
          <GradebookSheet rows={rows} teachers={teachers} />
        </>
      )}
    </>
  );
}
