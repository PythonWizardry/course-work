import { createContext, useContext } from 'react';

import type { User } from '../api/types.ts';

export interface AuthContextValue {
  /** The logged-in user, or null when logged out. */
  user: User | null;
  /** True while a saved token is being checked with GET /auth/me. */
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (value === null) {
    throw new Error('useAuth() must be used inside <AuthProvider>');
  }
  return value;
}
