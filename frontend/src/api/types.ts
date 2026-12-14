// TypeScript shapes of the backend's JSON (see backend/app/schemas/).

export type UserRole = 'ADMIN' | 'TEACHER' | 'STUDENT';

export interface User {
  id: number;
  email: string;
  role: UserRole;
  is_active: boolean;
}

export interface Token {
  access_token: string;
  token_type: 'bearer';
}

/** Every error body is `{detail}`; a 422 also lists the invalid fields. */
export interface ApiErrorBody {
  detail: string;
  errors?: { field: string; message: string }[];
}
