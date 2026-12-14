import { api } from './client.ts';
import type { Token, User } from './types.ts';

/** POST /auth/login takes an OAuth2 form (not JSON); the email goes in `username`. */
export async function login(email: string, password: string): Promise<Token> {
  const form = new URLSearchParams({ username: email, password });
  const { data } = await api.post<Token>('/auth/login', form);
  return data;
}

export async function getMe(): Promise<User> {
  const { data } = await api.get<User>('/auth/me');
  return data;
}
