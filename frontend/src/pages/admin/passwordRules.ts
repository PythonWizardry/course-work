// Password limits of the backend (TeacherCreate / StudentCreate: 8..128). Not trimmed: spaces are allowed.

/** Create form: a password is required. */
export function newPassword(value: string): string | null {
  return value.length >= 8 && value.length <= 128 ? null : 'From 8 to 128 characters';
}

/** Edit form: empty = keep the current password. */
export function optionalPassword(value: string): string | null {
  return value === '' ? null : newPassword(value);
}
