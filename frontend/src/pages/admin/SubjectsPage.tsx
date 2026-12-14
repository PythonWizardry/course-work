import { Alert, Button, Group, Loader, Pagination, Paper, Table, Text, Title } from '@mantine/core';
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { getErrorMessage, PAGE_SIZE } from '../../api/client.ts';
import { deleteSubject, listSubjects } from '../../api/subjects.ts';
import type { Subject } from '../../api/types.ts';
import { DeleteConfirmModal } from '../../components/DeleteConfirmModal.tsx';
import { SubjectFormModal } from './SubjectFormModal.tsx';

export function SubjectsPage() {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<Subject | 'new' | null>(null);
  const [deleting, setDeleting] = useState<Subject | null>(null);

  const subjectsQuery = useQuery({
    queryKey: ['subjects', page],
    queryFn: () => listSubjects(PAGE_SIZE, (page - 1) * PAGE_SIZE),
    placeholderData: keepPreviousData, // keep the old rows on screen while the next page loads
  });

  const deleteMutation = useMutation({
    mutationFn: (subject: Subject) => deleteSubject(subject.id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['subjects'] });
      setDeleting(null);
    },
  });

  function closeDelete() {
    setDeleting(null);
    deleteMutation.reset(); // forget the last error
  }

  return (
    <>
      <Group justify="space-between" mb="lg">
        <Title order={1} fz={28}>
          Subjects
        </Title>
        <Button onClick={() => setEditing('new')}>Add subject</Button>
      </Group>

      {subjectsQuery.isPending && <Loader />}
      {subjectsQuery.isError && (
        <Alert color="red" title="Could not load subjects">
          {getErrorMessage(subjectsQuery.error)}
        </Alert>
      )}
      {subjectsQuery.data && (
        <Paper withBorder radius="lg">
          <Table.ScrollContainer type="native" minWidth={480}>
            <Table highlightOnHover verticalSpacing="sm" horizontalSpacing="md">
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Name</Table.Th>
                  <Table.Th>ECTS credits</Table.Th>
                  <Table.Th w={200}>Actions</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {subjectsQuery.data.items.map((subject) => (
                  <Table.Tr key={subject.id}>
                    <Table.Td fw={600}>{subject.name}</Table.Td>
                    <Table.Td>{subject.ects_credits.toFixed(1)}</Table.Td>
                    <Table.Td>
                      <Group gap="xs" wrap="nowrap">
                        <Button variant="outline" onClick={() => setEditing(subject)}>
                          Edit
                        </Button>
                        <Button variant="outline" color="red.9" onClick={() => setDeleting(subject)}>
                          Delete
                        </Button>
                      </Group>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </Table.ScrollContainer>
          {subjectsQuery.data.items.length === 0 && (
            <Text c="dimmed" p="md">
              No subjects yet.
            </Text>
          )}
        </Paper>
      )}
      <Pagination
        mt="md"
        total={Math.ceil((subjectsQuery.data?.total ?? 0) / PAGE_SIZE)}
        value={page}
        onChange={setPage}
        hideWithOnePage
      />

      {editing !== null && (
        <SubjectFormModal subject={editing === 'new' ? null : editing} onClose={() => setEditing(null)} />
      )}
      {deleting !== null && (
        <DeleteConfirmModal
          itemName={`subject ${deleting.name}`}
          onConfirm={() => deleteMutation.mutate(deleting)}
          onClose={closeDelete}
          isDeleting={deleteMutation.isPending}
          error={deleteMutation.error}
        />
      )}
    </>
  );
}
