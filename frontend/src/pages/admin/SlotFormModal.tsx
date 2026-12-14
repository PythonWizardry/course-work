import { Alert, Button, Group, Modal, Select, SimpleGrid, Stack, TextInput } from '@mantine/core';
import { hasLength, isNotEmpty, useForm } from '@mantine/form';
import { useMutation, useQueryClient } from '@tanstack/react-query';

import { getErrorMessage } from '../../api/client.ts';
import { createSlot, updateSlot } from '../../api/schedule.ts';
import type { ScheduleSlot } from '../../api/types.ts';
import { DAY_NAMES, PAIR_NUMBERS } from '../../components/week.ts';
import { useAllSubjects } from '../../hooks/useAllSubjects.ts';
import { useAllTeachers } from '../../hooks/useAllTeachers.ts';

interface SlotFormValues {
  subject_id: number | null;
  teacher_id: number | null;
  room: string;
  day_of_week: number;
  pair_number: number;
}

interface SlotFormModalProps {
  groupId: number;
  groupName: string;
  /** The class being edited, or null to add one at `day` / `pair`. */
  slot: ScheduleSlot | null;
  day: number;
  pair: number;
  onClose: () => void;
  /** Edit mode only: ask the page to confirm and delete this class. */
  onDelete: () => void;
}

const DAY_OPTIONS = DAY_NAMES.map((name, index) => ({ value: index + 1, label: name }));
const PAIR_OPTIONS = PAIR_NUMBERS.map((pair) => ({ value: pair, label: `Pair ${pair}` }));

/** Add or edit one class of a group. Render only while open. */
export function SlotFormModal({ groupId, groupName, slot, day, pair, onClose, onDelete }: SlotFormModalProps) {
  const queryClient = useQueryClient();
  const subjectsQuery = useAllSubjects();
  const teachersQuery = useAllTeachers();

  const form = useForm<SlotFormValues>({
    mode: 'uncontrolled',
    initialValues: {
      subject_id: slot?.subject_id ?? null,
      teacher_id: slot?.teacher_id ?? null,
      room: slot?.room ?? '',
      day_of_week: slot?.day_of_week ?? day,
      pair_number: slot?.pair_number ?? pair,
    },
    validate: {
      subject_id: isNotEmpty('Choose a subject'),
      teacher_id: isNotEmpty('Choose a teacher'),
      room: hasLength({ min: 1, max: 20 }, 'Required, at most 20 characters'),
    },
  });

  const saveMutation = useMutation({
    mutationFn: (values: SlotFormValues) => {
      // Both ids are checked by the validators.
      const body = { ...values, group_id: groupId, subject_id: values.subject_id!, teacher_id: values.teacher_id! };
      return slot ? updateSlot(slot.id, body) : createSlot(body);
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['schedule'] });
      onClose();
    },
  });

  const subjectOptions = (subjectsQuery.data ?? []).map((subject) => ({ value: subject.id, label: subject.name }));
  // A deactivated teacher gets no new classes, but keeps the classes they already have.
  const teacherOptions = (teachersQuery.data ?? []).map((teacher) => ({
    value: teacher.id,
    label: teacher.is_active ? teacher.full_name : `${teacher.full_name} (inactive)`,
    disabled: !teacher.is_active && teacher.id !== slot?.teacher_id,
  }));

  return (
    <Modal opened onClose={onClose} title={slot ? `Edit class of ${groupName}` : `Add class for ${groupName}`} centered>
      <form onSubmit={form.onSubmit((values) => saveMutation.mutate(values))}>
        <Stack>
          {saveMutation.isError && (
            <Alert color="red" title="Not saved">
              {getErrorMessage(saveMutation.error)}
            </Alert>
          )}
          <Select
            label="Subject"
            data={subjectOptions}
            searchable
            key={form.key('subject_id')}
            {...form.getInputProps('subject_id')}
          />
          <Select
            label="Teacher"
            data={teacherOptions}
            searchable
            key={form.key('teacher_id')}
            {...form.getInputProps('teacher_id')}
          />
          <TextInput label="Room" placeholder="101" key={form.key('room')} {...form.getInputProps('room')} />
          <SimpleGrid cols={2}>
            <Select
              label="Day"
              data={DAY_OPTIONS}
              allowDeselect={false}
              key={form.key('day_of_week')}
              {...form.getInputProps('day_of_week')}
            />
            <Select
              label="Pair"
              data={PAIR_OPTIONS}
              allowDeselect={false}
              key={form.key('pair_number')}
              {...form.getInputProps('pair_number')}
            />
          </SimpleGrid>
          <Group justify="space-between">
            {slot ? (
              <Button variant="outline" color="red.9" onClick={onDelete}>
                Delete
              </Button>
            ) : (
              <span />
            )}
            <Group>
              <Button variant="outline" onClick={onClose}>
                Cancel
              </Button>
              <Button type="submit" loading={saveMutation.isPending}>
                Save
              </Button>
            </Group>
          </Group>
        </Stack>
      </form>
    </Modal>
  );
}
