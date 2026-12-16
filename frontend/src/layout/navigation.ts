import type { UserRole } from '../api/types.ts';

export interface NavItem {
  label: string;
  path: string;
}

/** Sidebar items per role (frontend/DESIGN.md, "Layout"). A new page = one new row here. */
export const NAV_ITEMS: Record<UserRole, NavItem[]> = {
  ADMIN: [
    { label: 'Groups', path: '/admin/groups' },
    { label: 'Subjects', path: '/admin/subjects' },
    { label: 'Teachers', path: '/admin/teachers' },
    { label: 'Students', path: '/admin/students' },
    { label: 'Schedule', path: '/admin/schedule' },
    { label: 'Gradebooks', path: '/admin/gradebooks' },
    { label: 'Reports', path: '/admin/reports' },
    { label: 'Settings', path: '/admin/settings' },
  ],
  TEACHER: [
    { label: 'My schedule', path: '/teacher/schedule' },
    { label: 'Gradebook', path: '/teacher/gradebook' },
  ],
  STUDENT: [
    { label: 'Profile', path: '/student/profile' },
    { label: 'My grades', path: '/student/grades' },
    { label: 'Debts', path: '/student/debts' },
    { label: 'My schedule', path: '/student/schedule' },
  ],
};

/** Where a user lands after login: the first item of their menu. */
export function homePath(role: UserRole): string {
  return NAV_ITEMS[role][0].path;
}
