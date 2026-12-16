import { Alert, Button, Group, Modal, NumberInput, Stack, Text } from '@mantine/core';
import { isInRange, useForm } from '@mantine/form';
import { useMutation, useQueryClient } from '@tanstack/react-query';

import { getErrorMessage } from '../../api/client.ts';
import { recordGrade } from '../../api/grades.ts';
import type { GradeStatus, TeacherGrade } from '../../api/types.ts';

/** What a failing score leads to (backend/app/domain/grade_states.py). A passed grade can't be recorded again. */
const IF_FAILED: Record<Exclude<GradeStatus, 'PASSED'>, string> = {
  NOT_GRADED: 'a failing score becomes a debt',
  DEBT: 'a failed retake goes to the commission',
  COMMISSION: 'after another failing score the grade stays with the commission',
};

/** Record the first score or a retake of one student. Render only while open. */
export function GradeFormModal({ grade, onClose }: { grade: TeacherGrade; onClose: () => void }) {
  const queryClient = useQueryClient();

  const saveMutation = useMutation({
    mutationFn: (score: number) => recordGrade(grade.id, score),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['grades'] });
      onClose();
    },
    // Refused = the row has changed meanwhile (graded in another tab, given to another teacher): reload the table.
    onError: () => queryClient.invalidateQueries({ queryKey: ['grades'] }),
  });

  // An empty NumberInput holds ''; the validator lets only numbers through.
  const form = useForm<{ score: number | '' }>({
    mode: 'uncontrolled',
    initialValues: { score: '' },
    validate: { score: isInRange({ min: 0, max: 100 }, 'A whole number from 0 to 100') },
  });

  return (
    <Modal
      opened
      onClose={onClose}
      title={`${grade.status === 'NOT_GRADED' ? 'Grade' : 'Retake of'} ${grade.student_name}`}
      centered
    >
      <form onSubmit={form.onSubmit(({ score }) => saveMutation.mutate(Number(score)))}>
        <Stack>
          <Text size="sm">
            {grade.subject_name}, semester {grade.semester}
            {grade.score !== null && `. Last score: ${grade.score}`}
          </Text>
          {saveMutation.isError && (
            <Alert color="red" title="Not saved">
              {getErrorMessage(saveMutation.error)}
            </Alert>
          )}
          <NumberInput
            label="Score"
            min={0}
            max={100}
            allowDecimal={false}
            clampBehavior="none" // 850 shows an error instead of silently becoming 100
            data-autofocus
            key={form.key('score')}
            {...form.getInputProps('score')}
          />
          {grade.status !== 'PASSED' && (
            <Text size="sm" c="dimmed">
              Check the score before saving: a passing score is final, {IF_FAILED[grade.status]}.
            </Text>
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
