import { Alert, Button, Group as MantineGroup, Modal, NumberInput, Stack, TextInput } from '@mantine/core';
import { hasLength, isInRange, useForm } from '@mantine/form';
import { useMutation, useQueryClient } from '@tanstack/react-query';

import { getErrorMessage } from '../../api/client.ts';
import { createGroup, updateGroup } from '../../api/groups.ts';
import type { Group, GroupIn } from '../../api/types.ts';

/** Create (group = null) or edit a group. Render only while open: the form starts from `group`. */
export function GroupFormModal({ group, onClose }: { group: Group | null; onClose: () => void }) {
  const queryClient = useQueryClient();

  // Limits are the backend's (schemas/group.py), so most mistakes are caught before sending.
  const form = useForm<GroupIn>({
    mode: 'uncontrolled',
    initialValues: group
      ? { name: group.name, faculty: group.faculty, specialty: group.specialty, year_of_study: group.year_of_study }
      : { name: '', faculty: '', specialty: '', year_of_study: 1 },
    validate: {
      name: hasLength({ min: 1, max: 20 }, 'Required, at most 20 characters'),
      faculty: hasLength({ min: 1, max: 150 }, 'Required, at most 150 characters'),
      specialty: hasLength({ min: 1, max: 150 }, 'Required, at most 150 characters'),
      year_of_study: isInRange({ min: 1, max: 6 }, 'From 1 to 6'),
    },
  });

  const saveMutation = useMutation({
    mutationFn: (values: GroupIn) => (group ? updateGroup(group.id, values) : createGroup(values)),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['groups'] });
      onClose();
    },
  });

  return (
    <Modal opened onClose={onClose} title={group ? `Edit group ${group.name}` : 'Add group'} centered>
      <form onSubmit={form.onSubmit((values) => saveMutation.mutate(values))}>
        <Stack>
          {saveMutation.isError && (
            <Alert color="red" title="Not saved">
              {getErrorMessage(saveMutation.error)}
            </Alert>
          )}
          <TextInput label="Name" placeholder="KN-21" key={form.key('name')} {...form.getInputProps('name')} />
          <TextInput label="Faculty" key={form.key('faculty')} {...form.getInputProps('faculty')} />
          <TextInput label="Specialty" key={form.key('specialty')} {...form.getInputProps('specialty')} />
          <NumberInput
            label="Year of study"
            min={1}
            max={6}
            allowDecimal={false}
            key={form.key('year_of_study')}
            {...form.getInputProps('year_of_study')}
          />
          <MantineGroup justify="flex-end">
            <Button variant="outline" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" loading={saveMutation.isPending}>
              Save
            </Button>
          </MantineGroup>
        </Stack>
      </form>
    </Modal>
  );
}
