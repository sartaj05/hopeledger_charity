const ACCESS_TOKEN_KEY = "charity_access_token";
const REFRESH_TOKEN_KEY = "charity_refresh_token";
const USER_KEY = "charity_user";

export function saveAuthData({ access, refresh, user }) {
  if (access) {
    localStorage.setItem(ACCESS_TOKEN_KEY, access);
  }

  if (refresh) {
    localStorage.setItem(REFRESH_TOKEN_KEY, refresh);
  }

  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }
}

export function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function getCurrentUser() {
  const rawUser = localStorage.getItem(USER_KEY);

  if (!rawUser) {
    return null;
  }

  try {
    return JSON.parse(rawUser);
  } catch {
    clearAuthData();
    return null;
  }
}

export function clearAuthData() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export function isAuthenticated() {
  return Boolean(getAccessToken());
}

export function isSuperAdmin() {
  const user = getCurrentUser();
  return user?.role === "SUPERADMIN";
}

export function isCharityUser() {
  const user = getCurrentUser();
  return user?.role === "CHARITY";
}

export function isNormalUser() {
  const user = getCurrentUser();
  return user?.role === "NORMAL_USER";
}