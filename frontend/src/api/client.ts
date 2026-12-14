import axios from 'axios';

import type { ApiErrorBody } from './types.ts';

const TOKEN_KEY = 'access_token';

/** Rows per page in the admin tables (the API allows up to 100). */
export const PAGE_SIZE = 20;

/** The only place that touches the saved JWT. */
export const tokenStorage = {
  get: (): string | null => localStorage.getItem(TOKEN_KEY),
  set: (token: string): void => localStorage.setItem(TOKEN_KEY, token),
  clear: (): void => localStorage.removeItem(TOKEN_KEY),
};

/** Shared axios instance: every API call goes through it. */
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api/v1',
});

api.interceptors.request.use((config) => {
  const token = tokenStorage.get();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Set by AuthProvider, so the client can log out without importing React code.
let onUnauthorized: () => void = () => {};

export function setUnauthorizedHandler(handler: () => void): void {
  onUnauthorized = handler;
}

api.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    // A 401 for a request that carried a token = the token expired or was rejected.
    // A 401 without a token is a wrong password on the login form: no logout.
    if (
      axios.isAxiosError(error) &&
      error.response?.status === 401 &&
      error.config?.headers.Authorization
    ) {
      tokenStorage.clear();
      onUnauthorized();
    }
    return Promise.reject(error);
  },
);

/** A message to show the user for a failed API call. */
export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError<ApiErrorBody>(error)) {
    // No response: server down, network error, or a 500 (it has no CORS header, see backend api/errors.py).
    if (!error.response) {
      return 'Cannot reach the server. Please try again later.';
    }
    const { detail, errors } = error.response.data ?? {};
    if (typeof detail === 'string') {
      // 422: "Validation failed: name: String should have at most 20 characters"
      const fields = errors?.map((e) => `${e.field.replace(/^body\./, '')}: ${e.message}`);
      return fields?.length ? `${detail}: ${fields.join('; ')}` : detail;
    }
  }
  return 'Something went wrong. Please try again.';
}
