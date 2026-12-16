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

/** One class in the weekly schedule, with the names a timetable needs. */
export interface ScheduleSlot {
  id: number;
  group_id: number;
  group_name: string;
  subject_id: number;
  subject_name: string;
  teacher_id: number;
  teacher_name: string;
  /** Stored uppercase by the backend. */
  room: string;
  /** 1 = Monday ... 6 = Saturday */
  day_of_week: number;
  /** 1 ... 8 */
  pair_number: number;
}

export type ScheduleSlotIn = Pick<
  ScheduleSlot,
  'group_id' | 'subject_id' | 'teacher_id' | 'room' | 'day_of_week' | 'pair_number'
>;

export type AssessmentType = 'CREDIT' | 'EXAM';

/** The four states of the backend's State pattern (`Grade.status`). */
export type GradeStatus = 'NOT_GRADED' | 'PASSED' | 'DEBT' | 'COMMISSION';

/** One grade row: the current state of one student in one subject and semester. */
export interface Grade {
  id: number;
  student_id: number;
  subject_id: number;
  /** The teacher the gradebook was opened for; only they can record the grade. */
  teacher_id: number;
  type: AssessmentType;
  semester: number;
  /** null until the first grading */
  score: number | null;
  attempt: number;
  status: GradeStatus;
  is_debt: boolean;
}

/** A row of a group gradebook: the grade with the student's name. */
export interface GradebookRow extends Grade {
  student_name: string;
  record_book_no: string;
}

/** A row assigned to the logged-in teacher, with the student's current group. */
export interface TeacherGrade extends GradebookRow {
  group_id: number;
  group_name: string;
  subject_name: string;
}

/** A grade as the student sees it: with the subject and teacher names. */
export interface StudentGrade extends Grade {
  subject_name: string;
  ects_credits: number;
  teacher_name: string;
}

/** GET /students/me/grades: the stored average and debt count, and every grade. */
export interface StudentGrades {
  average_grade: number | null;
  debts_count: number;
  grades: StudentGrade[];
}

/** Body of POST /gradebooks. */
export interface GradebookOpen {
  group_id: number;
  subject_id: number;
  teacher_id: number;
  semester: number;
  type: AssessmentType;
}

/** Which average-grade formula the backend uses (its Strategy pattern). */
export type AverageStrategy = 'simple' | 'credit_weighted' | 'semester';

/** GET and PUT /settings (PUT replaces both). */
export interface SystemSettings {
  pass_threshold: number;
  average_strategy: AverageStrategy;
}

export type ReportType = 'group-performance' | 'teacher-statistics' | 'academic-debts';

/** Filters of a report; teacher statistics ignores them. */
export interface ReportFilters {
  group_id: number | null;
  year_of_study: number | null;
}

/** One table line: column name -> value. */
export type ReportRow = Record<string, string | number | null>;

/** Every report has this shape (the backend's Template Method `Report.generate()`). */
export interface Report {
  title: string;
  columns: string[];
  rows: ReportRow[];
}

/** Every error body is `{detail}`; a 422 also lists the invalid fields. */
export interface ApiErrorBody {
  detail: string;
  errors?: { field: string; message: string }[];
}
