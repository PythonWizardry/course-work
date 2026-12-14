import { Navigate, Outlet, useLocation } from 'react-router';

import type { UserRole } from '../api/types.ts';
import { FullPageLoader } from '../components/FullPageLoader.tsx';
import { homePath } from '../layout/navigation.ts';
import { useAuth } from './AuthContext.ts';

/**
 * Route guard: renders the child routes only for a logged-in user (with one of `roles`, if given).
 * Only for navigation: the backend still checks every request (401 / 403).
 */
export function RequireAuth({ roles }: { roles?: UserRole[] }) {
  const { user, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return <FullPageLoader />;
  }
  if (user === null) {
    // Remember the page, so the login page can come back to it.
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  if (roles && !roles.includes(user.role)) {
    return <Navigate to={homePath(user.role)} replace />;
  }
  return <Outlet />;
}
