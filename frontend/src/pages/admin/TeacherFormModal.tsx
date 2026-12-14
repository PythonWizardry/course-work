import { Alert, Button, Group, Modal, PasswordInput, Stack, Switch, TextInput } from '@mantine/core';
import { hasLength, isEmail, useForm } from '@mantine/form';
import { useMutation, useQueryClient } from '@tanstack/react-query';

import { getErrorMessage } from '../../api/client.ts';
import { createTeacher, updateTeacher } from '../../api/teachers.ts';
import type { Teacher } from '../../api/types.ts';
import { newPassword, optionalPassword } from './passwordRules.ts';

interface TeacherFormValues {
  email: string;
  full_name: string;
  position: string;
  department: string;
  password: string;
  is_active: boolean;
}

/** Create (teacher = null) or edit a teacher and their login. Render only while open. */
export function TeacherFormModal({ teacher, onClose }: { teacher: Teacher | null; onClose: () => void }) {
  const queryClient = useQueryClient();

  // Limits are the backend's (schemas/teacher.py).
  const form = useForm<TeacherFormValues>({
    mode: 'uncontrolled',
    initialValues: {
      email: teacher?.email ?? '',
      full_name: teacher?.full_name ?? '',
      position: teacher?.position ?? '',
      department: teacher?.department ?? '',
      password: '',
      is_active: teacher?.is_active ?? true,
    },
    validate: {
      email: isEmail('Enter a valid email'),
      full_name: hasLength({ min: 1, max: 150 }, 'Required, at most 150 characters'),
      position: hasLength({ min: 1, max: 100 }, 'Required, at most 100 characters'),
      department: hasLength({ min: 1, max: 150 }, 'Required, at most 150 characters'),
      password: teacher ? optionalPassword : newPassword,
    },
  });

  const saveMutation = useMutation({
    mutationFn: ({ password, is_active, ...profile }: TeacherFormValues) =>
      teacher
        ? updateTeacher(teacher.id, { ...profile, is_active, password: password || null })
        : createTeacher({ ...profile, password }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['teachers'] });
      onClose();
    },
  });

  return (
    <Modal opened onClose={onClose} title={teacher ? `Edit ${teacher.full_name}` : 'Add teacher'} centered>
      <form onSubmit={form.onSubmit((values) => saveMutation.mutate(values))}>
        <Stack>
          {saveMutation.isError && (
            <Alert color="red" title="Not saved">
              {getErrorMessage(saveMutation.error)}
            </Alert>
          )}
          <TextInput label="Full name" key={form.key('full_name')} {...form.getInputProps('full_name')} />
          <TextInput label="Email (login)" type="email" key={form.key('email')} {...form.getInputProps('email')} />
          <TextInput label="Position" placeholder="Associate Professor" key={form.key('position')} {...form.getInputProps('position')} />
          <TextInput label="Department" key={form.key('department')} {...form.getInputProps('department')} />
          <PasswordInput
            label={teacher ? 'New password' : 'Password'}
            description={teacher ? 'Leave empty to keep the current password' : 'At least 8 characters'}
            autoComplete="new-password"
            key={form.key('password')}
            {...form.getInputProps('password')}
          />
          {teacher && (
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
