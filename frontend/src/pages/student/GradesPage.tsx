import { Alert, Box, Loader, Stack, Text, Title } from '@mantine/core';
import { useQuery } from '@tanstack/react-query';

import { getErrorMessage } from '../../api/client.ts';
import { getMyGrades } from '../../api/students.ts';
import { AverageCard } from './AverageCard.tsx';
import { GradesBySemester } from './GradesBySemester.tsx';

export function GradesPage() {
  const gradesQuery = useQuery({ queryKey: ['grades', 'student'], queryFn: getMyGrades });
  const grades = gradesQuery.data?.grades ?? [];

  return (
    <>
      <Title order={1} fz={28} mb="lg">
        My grades
      </Title>
      {gradesQuery.isPending && <Loader />}
      {gradesQuery.isError && (
        <Alert color="red" title="Could not load your grades">
          {getErrorMessage(gradesQuery.error)}
        </Alert>
      )}
      {gradesQuery.data && (
        <Stack gap="xl">
          <Box maw={320}>
            <AverageCard average={gradesQuery.data.average_grade} />
          </Box>
          {grades.length === 0 && <Text c="dimmed">You have no subjects in the gradebooks yet.</Text>}
          <GradesBySemester grades={grades} />
        </Stack>
      )}
    </>
  );
}
