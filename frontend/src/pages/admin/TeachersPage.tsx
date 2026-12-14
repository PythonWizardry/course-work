import { Alert, Button, Group, Loader, Pagination, Paper, Table, Text, Title } from '@mantine/core';
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { getErrorMessage, PAGE_SIZE } from '../../api/client.ts';
import { deleteTeacher, listTeachers } from '../../api/teachers.ts';
import type { Teacher } from '../../api/types.ts';
import { ActiveBadge } from '../../components/ActiveBadge.tsx';
import { DeleteConfirmModal } from '../../components/DeleteConfirmModal.tsx';
import { TeacherFormModal } from './TeacherFormModal.tsx';

export function TeachersPage() {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<Teacher | 'new' | null>(null);
  const [deleting, setDeleting] = useState<Teacher | null>(null);

  const teachersQuery = useQuery({
    queryKey: ['teachers', page],
    queryFn: () => listTeachers(PAGE_SIZE, (page - 1) * PAGE_SIZE),
    placeholderData: keepPreviousData,
  });

  const deleteMutation = useMutation({
    mutationFn: (teacher: Teacher) => deleteTeacher(teacher.id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['teachers'] });
      setDeleting(null);
    },
  });

  function closeDelete() {
    setDeleting(null);
    deleteMutation.reset();
  }

  return (
    <>
      <Group justify="space-between" mb="lg">
        <Title order={1} fz={28}>
          Teachers
        </Title>
        <Button onClick={() => setEditing('new')}>Add teacher</Button>
      </Group>

      {teachersQuery.isPending && <Loader />}
      {teachersQuery.isError && (
        <Alert color="red" title="Could not load teachers">
          {getErrorMessage(teachersQuery.error)}
        </Alert>
      )}
      {teachersQuery.data && (
        <Paper withBorder radius="lg">
          <Table.ScrollContainer type="native" minWidth={900}>
            <Table highlightOnHover verticalSpacing="sm" horizontalSpacing="md">
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Name</Table.Th>
                  <Table.Th>Email</Table.Th>
                  <Table.Th>Position</Table.Th>
                  <Table.Th>Department</Table.Th>
                  <Table.Th>Status</Table.Th>
                  <Table.Th w={200}>Actions</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {teachersQuery.data.items.map((teacher) => (
                  <Table.Tr key={teacher.id}>
                    <Table.Td fw={600}>{teacher.full_name}</Table.Td>
                    <Table.Td>{teacher.email}</Table.Td>
                    <Table.Td>{teacher.position}</Table.Td>
                    <Table.Td>{teacher.department}</Table.Td>
                    <Table.Td>
                      <ActiveBadge isActive={teacher.is_active} />
                    </Table.Td>
                    <Table.Td>
                      <Group gap="xs" wrap="nowrap">
                        <Button variant="outline" onClick={() => setEditing(teacher)}>
                          Edit
                        </Button>
                        <Button variant="outline" color="red.9" onClick={() => setDeleting(teacher)}>
                          Delete
                        </Button>
                      </Group>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </Table.ScrollContainer>
          {teachersQuery.data.items.length === 0 && (
            <Text c="dimmed" p="md">
              No teachers yet.
            </Text>
          )}
        </Paper>
      )}
      <Pagination
        mt="md"
        total={Math.ceil((teachersQuery.data?.total ?? 0) / PAGE_SIZE)}
        value={page}
        onChange={setPage}
        hideWithOnePage
      />

      {editing !== null && (
        <TeacherFormModal teacher={editing === 'new' ? null : editing} onClose={() => setEditing(null)} />
      )}
      {deleting !== null && (
        <DeleteConfirmModal
          itemName={`teacher ${deleting.full_name}`}
          onConfirm={() => deleteMutation.mutate(deleting)}
          onClose={closeDelete}
          isDeleting={deleteMutation.isPending}
          error={deleteMutation.error}
        />
      )}
    </>
  );
}
