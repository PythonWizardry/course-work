import { api } from './client.ts';
import type { ScheduleSlot, ScheduleSlotIn } from './types.ts';

/** One group's week, ordered by day and pair. */
export async function getGroupWeek(groupId: number): Promise<ScheduleSlot[]> {
  const { data } = await api.get<ScheduleSlot[]>('/schedule', { params: { group_id: groupId } });
  return data;
}

/** The logged-in user's week: a teacher's own classes, or the classes of a student's group. */
export async function getMyWeek(): Promise<ScheduleSlot[]> {
  const { data } = await api.get<ScheduleSlot[]>('/schedule/me');
  return data;
}

/** The backend checks group / teacher / room clashes and answers 409 with the reason. */
export async function createSlot(body: ScheduleSlotIn): Promise<ScheduleSlot> {
  const { data } = await api.post<ScheduleSlot>('/schedule/slots', body);
  return data;
}

export async function updateSlot(id: number, body: ScheduleSlotIn): Promise<ScheduleSlot> {
  const { data } = await api.put<ScheduleSlot>(`/schedule/slots/${id}`, body);
  return data;
}

export async function deleteSlot(id: number): Promise<void> {
  await api.delete(`/schedule/slots/${id}`);
}
