import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";

import apiClient, {
  setUnauthorizedHandler,
} from "../services/apiClient.js";
import { authService } from "../services/authService.js";
import {
  clearStoredToken,
  readStoredToken,
  storeToken,
} from "../utils/authStorage.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => readStoredToken());
  const [user, setUser] = useState(null);
  const [isInitializing, setIsInitializing] = useState(true);

  const clearSession = useCallback(() => {
    clearStoredToken();
    setToken(null);
    setUser(null);
  }, []);

  useEffect(
    () => setUnauthorizedHandler(clearSession),
    [clearSession],
  );

  useEffect(() => {
    let isMounted = true;
    const savedToken = readStoredToken();

    if (!savedToken) {
      setIsInitializing(false);
      return () => {
        isMounted = false;
      };
    }

    setToken(savedToken);
    authService
      .getCurrentUser()
      .then(({ data }) => {
        if (isMounted) setUser(data);
      })
      .catch((error) => {
        if (error.response?.status === 401) clearSession();
        if (isMounted && error.response?.status !== 401) setUser(null);
      })
      .finally(() => {
        if (isMounted) setIsInitializing(false);
      });

    return () => {
      isMounted = false;
    };
  }, [clearSession]);

  const login = useCallback(async (email, password) => {
    const { data } = await authService.login(email, password);
    const accessToken = data?.access_token;
    if (!accessToken) {
      throw new Error("La respuesta de autenticación no contiene un token.");
    }

    storeToken(accessToken);
    setToken(accessToken);
    try {
      const currentUser = await authService.getCurrentUser();
      setUser(currentUser.data);
      return currentUser.data;
    } catch (error) {
      clearSession();
      throw error;
    }
  }, [clearSession]);

  const register = useCallback(async (payload) => {
    await authService.register(payload);
    try {
      return await login(payload.email, payload.password);
    } catch {
      clearSession();
      const error = new Error(
        "La cuenta se creó, pero no se pudo iniciar sesión automáticamente.",
      );
      error.code = "AUTO_LOGIN_FAILED";
      throw error;
    }
  }, [clearSession, login]);

  const logout = useCallback(() => {
    clearSession();
  }, [clearSession]);

  const value = useMemo(
    () => ({
      user,
      token,
      isAuthenticated: Boolean(user && token),
      isInitializing,
      login,
      register,
      logout,
    }),
    [user, token, isInitializing, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export { AuthContext };
