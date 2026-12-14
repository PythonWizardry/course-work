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

export interface Teacher {
  id: number;
  email: string;
  is_active: boolean;
  full_name: string;
  position: string;
  department: string;
}

/** POST /teachers: the profile plus the password of the new login account. */
export interface TeacherCreate {
  email: string;
  full_name: string;
  position: string;
  department: string;
  password: string;
}

/** PUT /teachers/{id}: `is_active` and `password` change only when not null. */
export interface TeacherUpdate extends Omit<TeacherCreate, 'password'> {
  is_active: boolean | null;
  password: string | null;
}

export interface Student {
  id: number;
  email: string;
  is_active: boolean;
  full_name: string;
  record_book_no: string;
  group_id: number;
  group_name: string;
  /** Kept up to date by the backend observers; null until the first score. */
  average_grade: number | null;
  debts_count: number;
}

export interface StudentCreate {
  email: string;
  full_name: string;
  record_book_no: string;
  group_id: number;
  password: string;
}

export interface StudentUpdate extends Omit<StudentCreate, 'password'> {
  is_active: boolean | null;
  password: string | null;
}

/** Filters of GET /students; they can be combined. */
export interface StudentFilters {
  group_id: number | null;
  faculty: string | null;
  year_of_study: number | null;
}

/** Every error body is `{detail}`; a 422 also lists the invalid fields. */
export interface ApiErrorBody {
  detail: string;
  errors?: { field: string; message: string }[];
}
