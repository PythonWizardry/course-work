import { useQuery } from '@tanstack/react-query';

import { listAllTeachers } from '../api/teachers.ts';

/** All teachers, for dropdowns; refreshed whenever ['teachers'] is invalidated. */
export function useAllTeachers() {
  return useQuery({ queryKey: ['teachers', 'all'], queryFn: listAllTeachers });
}
