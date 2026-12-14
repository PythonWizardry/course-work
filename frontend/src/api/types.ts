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

/** One page of a list endpoint; `total` counts all pages. */
export interface Page<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface Group {
  id: number;
  name: string;
  faculty: string;
  specialty: string;
  year_of_study: number;
}

/** Body of POST / PUT (PUT replaces all fields). */
export type GroupIn = Omit<Group, 'id'>;

export interface Subject {
  id: number;
  name: string;
  ects_credits: number;
}

export type SubjectIn = Omit<Subject, 'id'>;

/** Every error body is `{detail}`; a 422 also lists the invalid fields. */
export interface ApiErrorBody {
  detail: string;
  errors?: { field: string; message: string }[];
}
