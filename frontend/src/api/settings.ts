import { api } from './client.ts';
import type { SystemSettings } from './types.ts';

export async function getSettings(): Promise<SystemSettings> {
  const { data } = await api.get<SystemSettings>('/settings');
  return data;
}

/** Saves both settings; the backend then recalculates every student's average. */
export async function updateSettings(body: SystemSettings): Promise<SystemSettings> {
  const { data } = await api.put<SystemSettings>('/settings', body);
  return data;
}
