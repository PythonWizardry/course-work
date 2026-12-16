import { api } from './client.ts';
import type { Grade, GradebookOpen, GradebookRow } from './types.ts';

/** Every grade row of the group for one subject, all semesters together. */
export async function getGroupGradebook(groupId: number, subjectId: number): Promise<GradebookRow[]> {
  const { data } = await api.get<GradebookRow[]>(`/groups/${groupId}/gradebook`, {
    params: { subject_id: subjectId },
  });
  return data;
}

/** Open a sheet, or open it again to fix the teacher and type of the rows that are not graded yet. */
export async function openGradebook(body: GradebookOpen): Promise<Grade[]> {
  const { data } = await api.post<Grade[]>('/gradebooks', body);
  return data;
}
