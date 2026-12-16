import { Alert, Loader, Text, Title } from '@mantine/core';
import { useQuery } from '@tanstack/react-query';

import { getErrorMessage } from '../api/client.ts';
import { getMyWeek } from '../api/schedule.ts';
import { ScheduleGrid } from '../components/ScheduleGrid.tsx';

/** The logged-in user's timetable, read-only. A teacher needs to see the group, a student the teacher. */
export function MySchedulePage({ secondLine }: { secondLine: 'teacher' | 'group' }) {
  const weekQuery = useQuery({ queryKey: ['schedule', 'me'], queryFn: getMyWeek });

  return (
    <>
      <Title order={1} fz={28} mb="lg">
        My schedule
      </Title>
      {weekQuery.isPending && <Loader />}
      {weekQuery.isError && (
        <Alert color="red" title="Could not load the schedule">
          {getErrorMessage(weekQuery.error)}
        </Alert>
      )}
      {weekQuery.data &&
        (weekQuery.data.length > 0 ? (
          <ScheduleGrid slots={weekQuery.data} secondLine={secondLine} />
        ) : (
          <Text c="dimmed">You have no classes in the schedule yet.</Text>
        ))}
    </>
  );
}
