import { api } from './client.ts';
import type { Page, Subject, SubjectIn } from './types.ts';

export async function listSubjects(limit: number, offset: number): Promise<Page<Subject>> {
  const { data } = await api.get<Page<Subject>>('/subjects', { params: { limit, offset } });
  return data;
}

export async function createSubject(body: SubjectIn): Promise<Subject> {
  const { data } = await api.post<Subject>('/subjects', body);
  return data;
}

export async function updateSubject(id: number, body: SubjectIn): Promise<Subject> {
  const { data } = await api.put<Subject>(`/subjects/${id}`, body);
  return data;
}

export async function deleteSubject(id: number): Promise<void> {
  await api.delete(`/subjects/${id}`);
}
