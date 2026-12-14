import { Alert, Button, Group, Loader, Pagination, Paper, Select, Table, Text, Title } from '@mantine/core';
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { getErrorMessage, PAGE_SIZE } from '../../api/client.ts';
import { deleteStudent, listStudents } from '../../api/students.ts';
import type { Student, StudentFilters } from '../../api/types.ts';
import { ActiveBadge } from '../../components/ActiveBadge.tsx';
import { DeleteConfirmModal } from '../../components/DeleteConfirmModal.tsx';
import { useAllGroups } from '../../hooks/useAllGroups.ts';
import { StudentFormModal } from './StudentFormModal.tsx';

const NO_FILTERS: StudentFilters = { group_id: null, faculty: null, year_of_study: null };
const YEAR_OPTIONS = [1, 2, 3, 4, 5, 6].map((year) => ({ value: year, label: `Year ${year}` }));

export function StudentsPage() {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState<StudentFilters>(NO_FILTERS);
  const [editing, setEditing] = useState<Student | 'new' | null>(null);
  const [deleting, setDeleting] = useState<Student | null>(null);
  const groupsQuery = useAllGroups();

  const studentsQuery = useQuery({
    queryKey: ['students', page, filters],
    queryFn: () => listStudents(PAGE_SIZE, (page - 1) * PAGE_SIZE, filters),
    placeholderData: keepPreviousData,
  });

  const deleteMutation = useMutation({
    mutationFn: (student: Student) => deleteStudent(student.id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['students'] });
      setDeleting(null);
    },
  });

  /** A new filter value always starts again from page 1. */
  function changeFilter(change: Partial<StudentFilters>) {
    setFilters((current) => ({ ...current, ...change }));
    setPage(1);
  }

  function closeDelete() {
    setDeleting(null);
    deleteMutation.reset();
  }

  const groups = groupsQuery.data ?? [];
  const groupOptions = groups.map((group) => ({ value: group.id, label: group.name }));
  const facultyOptions = [...new Set(groups.map((group) => group.faculty))].sort();

  return (
    <>
      <Group justify="space-between" mb="lg">
        <Title order={1} fz={28}>
          Students
        </Title>
        <Button onClick={() => setEditing('new')}>Add student</Button>
      </Group>

      <Group mb="md" align="flex-end">
        <Select
          label="Group"
          placeholder="All groups"
          data={groupOptions}
          value={filters.group_id}
          onChange={(group_id) => changeFilter({ group_id })}
          clearable
          searchable
          w={180}
        />
        <Select
          label="Faculty"
          placeholder="All faculties"
          data={facultyOptions}
          value={filters.faculty}
          onChange={(faculty) => changeFilter({ faculty })}
          clearable
          w={360}
        />
        <Select
          label="Year of study"
          placeholder="All years"
          data={YEAR_OPTIONS}
          value={filters.year_of_study}
          onChange={(year_of_study) => changeFilter({ year_of_study })}
          clearable
          w={160}
        />
      </Group>

      {studentsQuery.isPending && <Loader />}
      {studentsQuery.isError && (
        <Alert color="red" title="Could not load students">
          {getErrorMessage(studentsQuery.error)}
        </Alert>
      )}
      {studentsQuery.data && (
        <Paper withBorder radius="lg">
          {/* Email is left out of the table to fit the screen; it is in the edit form. */}
          <Table.ScrollContainer type="native" minWidth={860}>
            <Table highlightOnHover verticalSpacing="sm" horizontalSpacing="md">
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Name</Table.Th>
                  <Table.Th>Record book</Table.Th>
                  <Table.Th>Group</Table.Th>
                  <Table.Th ta="right">Average</Table.Th>
                  <Table.Th ta="right">Debts</Table.Th>
                  <Table.Th>Status</Table.Th>
                  <Table.Th w={200}>Actions</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {studentsQuery.data.items.map((student) => (
                  <Table.Tr key={student.id}>
                    <Table.Td fw={600}>{student.full_name}</Table.Td>
                    <Table.Td style={{ whiteSpace: 'nowrap' }}>{student.record_book_no}</Table.Td>
                    <Table.Td>{student.group_name}</Table.Td>
                    <Table.Td ta="right">{student.average_grade?.toFixed(2) ?? '—'}</Table.Td>
                    <Table.Td ta="right">{student.debts_count}</Table.Td>
                    <Table.Td>
                      <ActiveBadge isActive={student.is_active} />
                    </Table.Td>
                    <Table.Td>
                      <Group gap="xs" wrap="nowrap">
                        <Button variant="outline" onClick={() => setEditing(student)}>
                          Edit
                        </Button>
                        <Button variant="outline" color="red.9" onClick={() => setDeleting(student)}>
                          Delete
                        </Button>
                      </Group>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </Table.ScrollContainer>
          {studentsQuery.data.items.length === 0 && (
            <Text c="dimmed" p="md">
              No students match these filters.
            </Text>
          )}
        </Paper>
      )}
      <Group justify="space-between" mt="md">
        <Text size="sm" c="dimmed">
          {studentsQuery.data ? `${studentsQuery.data.total} students` : ''}
        </Text>
        <Pagination
          total={Math.ceil((studentsQuery.data?.total ?? 0) / PAGE_SIZE)}
          value={page}
          onChange={setPage}
          hideWithOnePage
        />
      </Group>

      {editing !== null && (
        <StudentFormModal student={editing === 'new' ? null : editing} onClose={() => setEditing(null)} />
      )}
      {deleting !== null && (
        <DeleteConfirmModal
          itemName={`student ${deleting.full_name}`}
          onConfirm={() => deleteMutation.mutate(deleting)}
          onClose={closeDelete}
          isDeleting={deleteMutation.isPending}
          error={deleteMutation.error}
        />
      )}
    </>
  );
}
