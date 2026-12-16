import { Alert, Loader, Paper, SimpleGrid, Stack, Text, Title } from '@mantine/core';
import { useQuery } from '@tanstack/react-query';

import { getErrorMessage } from '../../api/client.ts';
import { getMyProfile } from '../../api/students.ts';
import { AverageCard } from './AverageCard.tsx';

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <Text size="sm" c="dimmed">
        {label}
      </Text>
      <Text style={{ overflowWrap: 'anywhere' }}>{value}</Text>
    </div>
  );
}

export function ProfilePage() {
  const profileQuery = useQuery({ queryKey: ['students', 'me'], queryFn: getMyProfile });
  const student = profileQuery.data;

  return (
    <>
      <Title order={1} fz={28} mb="lg">
        Profile
      </Title>
      {profileQuery.isPending && <Loader />}
      {profileQuery.isError && (
        <Alert color="red" title="Could not load your profile">
          {getErrorMessage(profileQuery.error)}
        </Alert>
      )}
      {student && (
        <Stack gap="lg">
          <SimpleGrid cols={{ base: 1, sm: 2 }} spacing="lg">
            <AverageCard average={student.average_grade} />
            <Paper withBorder radius="lg" p="lg">
              <Text c="dimmed">Academic debts</Text>
              <Text fz={40} fw={700} lh={1.2}>
                {student.debts_count}
              </Text>
            </Paper>
          </SimpleGrid>
          <Paper withBorder radius="lg" p="lg">
            <Title order={2} fz={20} mb="md">
              {student.full_name}
            </Title>
            <SimpleGrid cols={{ base: 1, sm: 3 }}>
              <Field label="Group" value={student.group_name} />
              <Field label="Record book" value={student.record_book_no} />
              <Field label="Email" value={student.email} />
            </SimpleGrid>
          </Paper>
        </Stack>
      )}
    </>
  );
}
