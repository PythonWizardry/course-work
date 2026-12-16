import { api } from './client.ts';
import type {
  Page,
  Student,
  StudentCreate,
  StudentFilters,
  StudentGrade,
  StudentGrades,
  StudentUpdate,
} from './types.ts';

export async function listStudents(
  limit: number,
  offset: number,
  filters: StudentFilters,
): Promise<Page<Student>> {
  // axios leaves out null params, so an unset filter is simply not sent.
  const { data } = await api.get<Page<Student>>('/students', { params: { limit, offset, ...filters } });
  return data;
}

export async function createStudent(body: StudentCreate): Promise<Student> {
  const { data } = await api.post<Student>('/students', body);
  return data;
}

export async function updateStudent(id: number, body: StudentUpdate): Promise<Student> {
  const { data } = await api.put<Student>(`/students/${id}`, body);
  return data;
}

export async function deleteStudent(id: number): Promise<void> {
  await api.delete(`/students/${id}`);
}

/** The logged-in student's own record. */
export async function getMyProfile(): Promise<Student> {
  const { data } = await api.get<Student>('/students/me');
  return data;
}

/** The logged-in student's grades of all semesters, with the stored average and debt count. */
export async function getMyGrades(): Promise<StudentGrades> {
  const { data } = await api.get<StudentGrades>('/students/me/grades');
  return data;
}

/** The logged-in student's academic debts: grades in the DEBT or COMMISSION state. */
export async function getMyDebts(): Promise<StudentGrade[]> {
  const { data } = await api.get<StudentGrade[]>('/students/me/debts');
  return data;
}
