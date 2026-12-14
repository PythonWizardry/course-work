import { api } from './client.ts';
import type { Page, Teacher, TeacherCreate, TeacherUpdate } from './types.ts';

export async function listTeachers(limit: number, offset: number): Promise<Page<Teacher>> {
  const { data } = await api.get<Page<Teacher>>('/teachers', { params: { limit, offset } });
  return data;
}

/** All teachers in one request, for dropdowns (the API caps a page at 100). */
export async function listAllTeachers(): Promise<Teacher[]> {
  return (await listTeachers(100, 0)).items;
}

export async function createTeacher(body: TeacherCreate): Promise<Teacher> {
  const { data } = await api.post<Teacher>('/teachers', body);
  return data;
}

export async function updateTeacher(id: number, body: TeacherUpdate): Promise<Teacher> {
  const { data } = await api.put<Teacher>(`/teachers/${id}`, body);
  return data;
}

export async function deleteTeacher(id: number): Promise<void> {
  await api.delete(`/teachers/${id}`);
}
