import { api } from './client.ts';
import type { Group, GroupIn, Page } from './types.ts';

export async function listGroups(limit: number, offset: number): Promise<Page<Group>> {
  const { data } = await api.get<Page<Group>>('/groups', { params: { limit, offset } });
  return data;
}

/** All groups in one request, for dropdowns (the API caps a page at 100; a faculty has far fewer groups). */
export async function listAllGroups(): Promise<Group[]> {
  return (await listGroups(100, 0)).items;
}

export async function createGroup(body: GroupIn): Promise<Group> {
  const { data } = await api.post<Group>('/groups', body);
  return data;
}

export async function updateGroup(id: number, body: GroupIn): Promise<Group> {
  const { data } = await api.put<Group>(`/groups/${id}`, body);
  return data;
}

export async function deleteGroup(id: number): Promise<void> {
  await api.delete(`/groups/${id}`);
}
