import type { AuthStatus } from '../types';


export class ApiError extends Error {

  status: number;

  constructor(message: string, status: number) {
    super(message);

    this.name = 'ApiError';
    this.status = status;
  }
}


async function request<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {

  const headers = new Headers(init.headers);

  if (
    init.body &&
    !(init.body instanceof FormData) &&
    !headers.has('Content-Type')
  ) {
    headers.set(
      'Content-Type',
      'application/json',
    );
  }

  const response = await fetch(path, {
    ...init,
    headers,
    credentials: 'include',
    cache: 'no-store',
  });

  if (!response.ok) {

    let message = `Request failed (${response.status})`;

    try {
      const data = await response.json();

      if (typeof data?.detail === 'string') {

        message = data.detail;

      } else if (
        Array.isArray(data?.detail) &&
        data.detail.length > 0
      ) {

        message =
          data.detail
            .map((item: { msg?: string }) => item.msg)
            .filter(Boolean)
            .join('; ') || message;
      }

    } catch {
      // Preserve the default error message
      // if the response body is not JSON.
    }

    throw new ApiError(message, response.status);
  }

  return response.json() as Promise<T>;
}


export const api = {

  login: (password: string) =>
    request<AuthStatus>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ password }),
    }),

  logout: () =>
    request<{ ok: boolean }>('/api/auth/logout', {
      method: 'POST',
    }),

  me: () =>
    request<AuthStatus>('/api/auth/me'),

  changePassword: (
    current_password: string,
    new_password: string,
  ) =>
    request<{ ok: boolean; message: string }>(
      '/api/auth/change-password',
      {
        method: 'POST',
        body: JSON.stringify({
          current_password,
          new_password,
        }),
      },
    ),
};