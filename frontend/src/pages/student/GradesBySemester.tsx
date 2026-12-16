import { Stack, Title } from '@mantine/core';

import type { StudentGrade } from '../../api/types.ts';
import { GradesTable } from './GradesTable.tsx';

/** One table per semester, the newest first. */
export function GradesBySemester({ grades }: { grades: StudentGrade[] }) {
  const semesters = [...new Set(grades.map((grade) => grade.semester))].sort((a, b) => b - a);

  return (
    <Stack gap="xl">
      {semesters.map((semester) => (
        <section key={semester}>
          <Title order={2} fz={20} mb="sm">
            Semester {semester}
          </Title>
          <GradesTable grades={grades.filter((grade) => grade.semester === semester)} />
        </section>
      ))}
    </Stack>
  );
}
