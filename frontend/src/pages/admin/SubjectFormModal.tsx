import { Alert, Button, Group, Modal, NumberInput, Stack, TextInput } from '@mantine/core';
import { hasLength, isInRange, useForm } from '@mantine/form';
import { useMutation, useQueryClient } from '@tanstack/react-query';

import { getErrorMessage } from '../../api/client.ts';
import { createSubject, updateSubject } from '../../api/subjects.ts';
import type { Subject, SubjectIn } from '../../api/types.ts';

/** Create (subject = null) or edit a subject. Render only while open: the form starts from `subject`. */
export function SubjectFormModal({ subject, onClose }: { subject: Subject | null; onClose: () => void }) {
  const queryClient = useQueryClient();

  // Limits are the backend's (schemas/subject.py): ECTS is NUMERIC(3,1), so 0.1 .. 99.9.
  const form = useForm<SubjectIn>({
    mode: 'uncontrolled',
    initialValues: subject
      ? { name: subject.name, ects_credits: subject.ects_credits }
      : { name: '', ects_credits: 5 },
    validate: {
      name: hasLength({ min: 1, max: 150 }, 'Required, at most 150 characters'),
      ects_credits: isInRange({ min: 0.1, max: 99.9 }, 'From 0.1 to 99.9'),
    },
  });

  const saveMutation = useMutation({
    mutationFn: (values: SubjectIn) => (subject ? updateSubject(subject.id, values) : createSubject(values)),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['subjects'] });
      onClose();
    },
  });

  return (
    <Modal opened onClose={onClose} title={subject ? `Edit subject ${subject.name}` : 'Add subject'} centered>
      <form onSubmit={form.onSubmit((values) => saveMutation.mutate(values))}>
        <Stack>
          {saveMutation.isError && (
            <Alert color="red" title="Not saved">
              {getErrorMessage(saveMutation.error)}
            </Alert>
          )}
          <TextInput label="Name" placeholder="Databases" key={form.key('name')} {...form.getInputProps('name')} />
          <NumberInput
            label="ECTS credits"
            description={subject ? "Changing credits recalculates students' averages" : undefined}
            min={0.1}
            max={99.9}
            step={0.5}
            decimalScale={1}
            key={form.key('ects_credits')}
            {...form.getInputProps('ects_credits')}
          />
          <Group justify="flex-end">
            <Button variant="outline" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" loading={saveMutation.isPending}>
              Save
            </Button>
          </Group>
        </Stack>
      </form>
    </Modal>
  );
}
