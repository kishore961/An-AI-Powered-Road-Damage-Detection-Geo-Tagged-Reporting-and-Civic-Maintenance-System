import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import {
  fetchCurrentUser,
  loginAdmin as loginAdminApi,
  loginUser as loginUserApi,
  logoutUser as logoutUserApi,
  registerUser as registerUserApi,
} from '../api/auth';
import { TOKEN_STORAGE_KEY } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [loading, setLoading] = useState(true);

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setUser(null);
  }, []);

  const persistSession = useCallback((authResponse) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, authResponse.access_token);
    setToken(authResponse.access_token);
    setUser(authResponse.user);
    return authResponse.user;
  }, []);

  // Always verify token against FastAPI /auth/me on reload (never trust stale role data)
  useEffect(() => {
    let active = true;

    async function hydrate() {
      const savedToken = localStorage.getItem(TOKEN_STORAGE_KEY);
      if (!savedToken) {
        if (active) setLoading(false);
        return;
      }
      try {
        const me = await fetchCurrentUser();
        if (active) {
          setUser(me);
          setToken(savedToken);
        }
      } catch {
        if (active) {
          clearSession();
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    hydrate();
    return () => {
      active = false;
    };
  }, [clearSession]);

  const register = useCallback(
    async (payload) => {
      const data = await registerUserApi(payload);
      return persistSession(data);
    },
    [persistSession]
  );

  const login = useCallback(
    async (payload) => {
      const data = await loginUserApi(payload);
      return persistSession(data);
    },
    [persistSession]
  );

  const adminLogin = useCallback(
    async (payload) => {
      const data = await loginAdminApi(payload);
      return persistSession(data);
    },
    [persistSession]
  );

  const logout = useCallback(async () => {
    try {
      if (localStorage.getItem(TOKEN_STORAGE_KEY)) {
        await logoutUserApi();
      }
    } catch {
      // Token may already be expired; always clear local session
    } finally {
      clearSession();
    }
  }, [clearSession]);

  const updateUserState = useCallback((updatedUser) => {
    setUser(updatedUser);
  }, []);

  const refreshUser = useCallback(async () => {
    const me = await fetchCurrentUser();
    setUser(me);
    return me;
  }, []);

  const value = useMemo(
    () => ({
      user,
      token,
      loading,
      isAuthenticated: Boolean(user && token),
      isAdmin: Boolean(user && user.role === 'admin'),
      register,
      login,
      adminLogin,
      logout,
      refreshUser,
      updateUserState,
    }),
    [user, token, loading, register, login, adminLogin, logout, refreshUser, updateUserState]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside an AuthProvider.');
  }
  return ctx;
}
