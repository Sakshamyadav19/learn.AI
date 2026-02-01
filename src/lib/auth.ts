// Authentication utilities — JWT-based

const AUTH_KEY = "learnai_auth";

export interface AuthData {
  token: string;
  email: string;
  name: string;
  user_id: number;
}

export const storeAuth = (data: AuthData): void => {
  localStorage.setItem(AUTH_KEY, JSON.stringify(data));
};

export const getAuth = (): AuthData | null => {
  const raw = localStorage.getItem(AUTH_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthData;
  } catch {
    return null;
  }
};

export const getToken = (): string | null => {
  return getAuth()?.token ?? null;
};

export const getUserEmail = (): string | null => {
  return getAuth()?.email ?? null;
};

export const isAuthenticated = (): boolean => {
  return getAuth() !== null;
};

export const clearAuth = (): void => {
  localStorage.removeItem(AUTH_KEY);
};
