import { Alert, Loader, Text, Title } from '@mantine/core';
import { useQuery } from '@tanstack/react-query';

import { getErrorMessage } from '../../api/client.ts';
import { getMyDebts } from '../../api/students.ts';
import { GradesBySemester } from './GradesBySemester.tsx';

export function DebtsPage() {
  const debtsQuery = useQuery({ queryKey: ['grades', 'student', 'debts'], queryFn: getMyDebts });

  return (
    <>
      <Title order={1} fz={28} mb="lg">
        Debts
      </Title>
      {debtsQuery.isPending && <Loader />}
      {debtsQuery.isError && (
        <Alert color="red" title="Could not load your debts">
          {getErrorMessage(debtsQuery.error)}
        </Alert>
      )}
      {debtsQuery.data &&
        (debtsQuery.data.length > 0 ? (
          <>
            <Text c="dimmed" mb="lg">
              Academic debts: {debtsQuery.data.length}. A debt is retaken with the teacher of the subject; after a
              failed retake it goes to the commission.
            </Text>
            <GradesBySemester grades={debtsQuery.data} />
          </>
        ) : (
          <Text c="dimmed">You have no academic debts.</Text>
        ))}
    </>
  );
}
