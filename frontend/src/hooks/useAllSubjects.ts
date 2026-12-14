import { useQuery } from '@tanstack/react-query';

import { listAllSubjects } from '../api/subjects.ts';

/** All subjects, for dropdowns; refreshed whenever ['subjects'] is invalidated. */
export function useAllSubjects() {
  return useQuery({ queryKey: ['subjects', 'all'], queryFn: listAllSubjects });
}
