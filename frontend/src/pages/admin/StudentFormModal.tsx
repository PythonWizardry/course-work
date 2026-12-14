import { Alert, Button, Group, Modal, PasswordInput, Select, Stack, Switch, TextInput } from '@mantine/core';
import { hasLength, isEmail, isNotEmpty, useForm } from '@mantine/form';
import { useMutation, useQueryClient } from '@tanstack/react-query';

import { getErrorMessage } from '../../api/client.ts';
import { createStudent, updateStudent } from '../../api/students.ts';
import type { Student } from '../../api/types.ts';
import { useAllGroups } from '../../hooks/useAllGroups.ts';
import { newPassword, optionalPassword } from './passwordRules.ts';

interface StudentFormValues {
  email: string;
  full_name: string;
  record_book_no: string;
  group_id: number | null;
  password: string;
  is_active: boolean;
}

/** Create (student = null) or edit a student and their login. Render only while open. */
export function StudentFormModal({ student, onClose }: { student: Student | null; onClose: () => void }) {
  const queryClient = useQueryClient();
  const groupsQuery = useAllGroups();

  // Limits are the backend's (schemas/student.py).
  const form = useForm<StudentFormValues>({
    mode: 'uncontrolled',
    initialValues: {
      email: student?.email ?? '',
      full_name: student?.full_name ?? '',
      record_book_no: student?.record_book_no ?? '',
      group_id: student?.group_id ?? null,
      password: '',
      is_active: student?.is_active ?? true,
    },
    validate: {
      email: isEmail('Enter a valid email'),
      full_name: hasLength({ min: 1, max: 150 }, 'Required, at most 150 characters'),
      record_book_no: hasLength({ min: 1, max: 20 }, 'Required, at most 20 characters'),
      group_id: isNotEmpty('Choose a group'),
      password: student ? optionalPassword : newPassword,
    },
  });

  const saveMutation = useMutation({
    mutationFn: ({ password, is_active, group_id, ...profile }: StudentFormValues) => {
      const groupId = group_id as number; // checked by the validator
      return student
        ? updateStudent(student.id, { ...profile, group_id: groupId, is_active, password: password || null })
        : createStudent({ ...profile, group_id: groupId, password });
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['students'] });
      onClose();
    },
  });

  const groupOptions = (groupsQuery.data ?? []).map((group) => ({ value: group.id, label: group.name }));

  return (
    <Modal opened onClose={onClose} title={student ? `Edit ${student.full_name}` : 'Add student'} centered>
      <form onSubmit={form.onSubmit((values) => saveMutation.mutate(values))}>
        <Stack>
          {saveMutation.isError && (
            <Alert color="red" title="Not saved">
              {getErrorMessage(saveMutation.error)}
            </Alert>
          )}
          <TextInput label="Full name" key={form.key('full_name')} {...form.getInputProps('full_name')} />
          <TextInput label="Email (login)" type="email" key={form.key('email')} {...form.getInputProps('email')} />
          <TextInput
            label="Record book number"
            placeholder="RB-0001"
            key={form.key('record_book_no')}
            {...form.getInputProps('record_book_no')}
          />
          <Select
            label="Group"
            data={groupOptions}
            searchable
            disabled={groupsQuery.isPending}
            key={form.key('group_id')}
            {...form.getInputProps('group_id')}
          />
          <PasswordInput
            label={student ? 'New password' : 'Password'}
            description={student ? 'Leave empty to keep the current password' : 'At least 8 characters'}
            autoComplete="new-password"
            key={form.key('password')}
            {...form.getInputProps('password')}
          />
          {student && (
            <Switch
              label="Active (can log in)"
              key={form.key('is_active')}
              {...form.getInputProps('is_active', { type: 'checkbox' })}
            />
          )}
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
