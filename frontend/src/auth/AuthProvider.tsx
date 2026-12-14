import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';

import { getMe, login as loginRequest } from '../api/auth.ts';
import { setUnauthorizedHandler, tokenStorage } from '../api/client.ts';
import { AuthContext, type AuthContextValue } from './AuthContext.ts';

const ME_QUERY_KEY = ['auth', 'me'];

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [token, setToken] = useState<string | null>(tokenStorage.get);

  // Who is logged in. Runs only when there is a token, e.g. one saved before a page reload.
  const meQuery = useQuery({
    queryKey: ME_QUERY_KEY,
    queryFn: getMe,
    enabled: token !== null,
    retry: false,
    staleTime: Infinity,
  });

  const logout = useCallback(() => {
    tokenStorage.clear();
    setToken(null);
    queryClient.clear(); // the next user must not see this user's cached data
  }, [queryClient]);

  // The API client calls this on a 401 (expired or rejected token).
  useEffect(() => {
    setUnauthorizedHandler(logout);
    return () => setUnauthorizedHandler(() => {});
  }, [logout]);

  const login = useCallback(
    async (email: string, password: string) => {
      const { access_token } = await loginRequest(email, password);
      tokenStorage.set(access_token);
      try {
        // Load the user before switching state, so the app never sees "token but no user".
        await queryClient.fetchQuery({ queryKey: ME_QUERY_KEY, queryFn: getMe });
      } catch (error) {
        tokenStorage.clear();
        throw error;
      }
      setToken(access_token);
    },
    [queryClient],
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      user: token !== null ? (meQuery.data ?? null) : null,
      isLoading: token !== null && meQuery.isPending,
      login,
      logout,
    }),
    [token, meQuery.data, meQuery.isPending, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
