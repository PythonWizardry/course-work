import { Alert, Button, Group as MantineGroup, Loader, Pagination, Paper, Table, Text, Title } from '@mantine/core';
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { getErrorMessage, PAGE_SIZE } from '../../api/client.ts';
import { deleteGroup, listGroups } from '../../api/groups.ts';
import type { Group } from '../../api/types.ts';
import { DeleteConfirmModal } from '../../components/DeleteConfirmModal.tsx';
import { GroupFormModal } from './GroupFormModal.tsx';

export function GroupsPage() {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<Group | 'new' | null>(null);
  const [deleting, setDeleting] = useState<Group | null>(null);

  const groupsQuery = useQuery({
    queryKey: ['groups', page],
    queryFn: () => listGroups(PAGE_SIZE, (page - 1) * PAGE_SIZE),
    placeholderData: keepPreviousData, // keep the old rows on screen while the next page loads
  });

  const deleteMutation = useMutation({
    mutationFn: (group: Group) => deleteGroup(group.id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['groups'] });
      setDeleting(null);
    },
  });

  function closeDelete() {
    setDeleting(null);
    deleteMutation.reset(); // forget the last error
  }

  return (
    <>
      <MantineGroup justify="space-between" mb="lg">
        <Title order={1} fz={28}>
          Groups
        </Title>
        <Button onClick={() => setEditing('new')}>Add group</Button>
      </MantineGroup>

      {groupsQuery.isPending && <Loader />}
      {groupsQuery.isError && (
        <Alert color="red" title="Could not load groups">
          {getErrorMessage(groupsQuery.error)}
        </Alert>
      )}
      {groupsQuery.data && (
        <Paper withBorder radius="lg">
          <Table.ScrollContainer type="native" minWidth={640}>
            <Table highlightOnHover verticalSpacing="sm" horizontalSpacing="md">
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Name</Table.Th>
                  <Table.Th>Faculty</Table.Th>
                  <Table.Th>Specialty</Table.Th>
                  <Table.Th>Year</Table.Th>
                  <Table.Th w={200}>Actions</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {groupsQuery.data.items.map((group) => (
                  <Table.Tr key={group.id}>
                    <Table.Td fw={600}>{group.name}</Table.Td>
                    <Table.Td>{group.faculty}</Table.Td>
                    <Table.Td>{group.specialty}</Table.Td>
                    <Table.Td>{group.year_of_study}</Table.Td>
                    <Table.Td>
                      <MantineGroup gap="xs" wrap="nowrap">
                        <Button variant="outline" onClick={() => setEditing(group)}>
                          Edit
                        </Button>
                        <Button variant="outline" color="red.9" onClick={() => setDeleting(group)}>
                          Delete
                        </Button>
                      </MantineGroup>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </Table.ScrollContainer>
          {groupsQuery.data.items.length === 0 && (
            <Text c="dimmed" p="md">
              No groups yet.
            </Text>
          )}
        </Paper>
      )}
      <Pagination
        mt="md"
        total={Math.ceil((groupsQuery.data?.total ?? 0) / PAGE_SIZE)}
        value={page}
        onChange={setPage}
        hideWithOnePage
      />

      {editing !== null && (
        <GroupFormModal group={editing === 'new' ? null : editing} onClose={() => setEditing(null)} />
      )}
      {deleting !== null && (
        <DeleteConfirmModal
          itemName={`group ${deleting.name}`}
          onConfirm={() => deleteMutation.mutate(deleting)}
          onClose={closeDelete}
          isDeleting={deleteMutation.isPending}
          error={deleteMutation.error}
        />
      )}
    </>
  );
}
