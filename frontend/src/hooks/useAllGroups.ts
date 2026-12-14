import { useQuery } from '@tanstack/react-query';

import { listAllGroups } from '../api/groups.ts';

/**
 * All groups, for dropdowns and filters. The key starts with 'groups', so any change
 * on the Groups page (which invalidates ['groups']) refreshes it too.
 */
export function useAllGroups() {
  return useQuery({ queryKey: ['groups', 'all'], queryFn: listAllGroups });
}
