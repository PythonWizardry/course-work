import { api } from './client.ts';
import type { Grade, TeacherGrade } from './types.ts';

/** Every row the logged-in teacher may grade: all groups, subjects and semesters. */
export async function getMyGradebookRows(): Promise<TeacherGrade[]> {
  const { data } = await api.get<TeacherGrade[]>('/teachers/me/grades');
  return data;
}

/** First grading or retake; the backend decides the new state (State pattern). */
export async function recordGrade(id: number, score: number): Promise<Grade> {
  const { data } = await api.put<Grade>(`/grades/${id}`, { score });
  return data;
}
