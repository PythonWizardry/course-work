import { Alert, Group, Loader, Select, Text, Title } from '@mantine/core';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { getErrorMessage } from '../../api/client.ts';
import { deleteSlot, getGroupWeek } from '../../api/schedule.ts';
import type { ScheduleSlot } from '../../api/types.ts';
import { DeleteConfirmModal } from '../../components/DeleteConfirmModal.tsx';
import { ScheduleGrid } from '../../components/ScheduleGrid.tsx';
import { DAY_NAMES } from '../../components/week.ts';
import { useAllGroups } from '../../hooks/useAllGroups.ts';
import { SlotFormModal } from './SlotFormModal.tsx';

/** The open form: an existing class, or an empty cell (day + pair) to fill. */
type Editing = { slot: ScheduleSlot | null; day: number; pair: number };

export function SchedulePage() {
  const queryClient = useQueryClient();
  const groupsQuery = useAllGroups();
  const [selectedGroupId, setSelectedGroupId] = useState<number | null>(null);
  const [editing, setEditing] = useState<Editing | null>(null);
  const [deleting, setDeleting] = useState<ScheduleSlot | null>(null);

  // Until the admin picks one, show the first group.
  const groups = groupsQuery.data ?? [];
  const group = groups.find((g) => g.id === selectedGroupId) ?? groups[0] ?? null;

  const weekQuery = useQuery({
    queryKey: ['schedule', 'group', group?.id],
    queryFn: () => getGroupWeek(group!.id),
    enabled: group !== null,
  });

  const deleteMutation = useMutation({
    mutationFn: (slot: ScheduleSlot) => deleteSlot(slot.id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['schedule'] });
      setDeleting(null);
    },
  });

  function closeDelete() {
    setDeleting(null);
    deleteMutation.reset();
  }

  return (
    <>
      <Group justify="space-between" mb="lg" align="flex-end">
        <Title order={1} fz={28}>
          Schedule
        </Title>
        <Select
          label="Group"
          data={groups.map((g) => ({ value: g.id, label: g.name }))}
          value={group?.id ?? null}
          onChange={setSelectedGroupId}
          allowDeselect={false}
          searchable
          w={200}
        />
      </Group>
      <Text c="dimmed" mb="md">
        Click an empty cell to add a class, or a class to change or delete it. Clashes of the group, the teacher or
        the room are refused with the reason.
      </Text>

      {(groupsQuery.isPending || weekQuery.isLoading) && <Loader />}
      {groupsQuery.isSuccess && groups.length === 0 && <Text c="dimmed">Add a group first.</Text>}
      {weekQuery.isError && (
        <Alert color="red" title="Could not load the schedule">
          {getErrorMessage(weekQuery.error)}
        </Alert>
      )}
      {weekQuery.data && (
        <ScheduleGrid
          slots={weekQuery.data}
          secondLine="teacher"
          onSlotClick={(slot) => setEditing({ slot, day: slot.day_of_week, pair: slot.pair_number })}
          onEmptyClick={(day, pair) => setEditing({ slot: null, day, pair })}
        />
      )}

      {editing !== null && group !== null && (
        <SlotFormModal
          groupId={group.id}
          groupName={group.name}
          slot={editing.slot}
          day={editing.day}
          pair={editing.pair}
          onClose={() => setEditing(null)}
          onDelete={() => {
            setDeleting(editing.slot);
            setEditing(null);
          }}
        />
      )}
      {deleting !== null && (
        <DeleteConfirmModal
          itemName={`${deleting.subject_name} (${DAY_NAMES[deleting.day_of_week - 1]}, pair ${deleting.pair_number})`}
          onConfirm={() => deleteMutation.mutate(deleting)}
          onClose={closeDelete}
          isDeleting={deleteMutation.isPending}
          error={deleteMutation.error}
        />
      )}
    </>
  );
}
