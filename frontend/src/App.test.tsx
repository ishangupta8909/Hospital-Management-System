// @vitest-environment jsdom

import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest';

import {
  cleanup,
  fireEvent,
  render,
  screen,
} from '@testing-library/react';

import { MemoryRouter } from 'react-router-dom';

import App from './App';
import { api, ApiError } from './api/client';


const staffSession = {
  authenticated: true,
  role: 'staff',
  clinic_name: 'Test Hospital',
};


function renderApp(path: string) {
  vi.spyOn(api, 'getDashboard').mockResolvedValue({
    patients_total: 0,
    doctors_available: 0,
    doctors_total: 0,
    beds_available: 0,
    beds_occupied: 0,
    beds_total: 0,
    bed_occupancy_pct: 0,
    pending_admissions: 0,
    currently_admitted: 0,
    temporarily_out: 0,
    today_checkins: 0,
    pending_preview: [],
    available_doctors: [],
    recent_movements: [],
  });

  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}


afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});


describe('Hospital Management System authentication', () => {

  it('renders the public landing page', async () => {

    vi.spyOn(api, 'me').mockRejectedValue(
      new ApiError('Unauthorized', 401),
    );

    renderApp('/');

    expect(
      await screen.findByRole('heading', {
        name: 'Hospital Management System',
      }),
    ).toBeTruthy();
  });


  it('redirects unauthenticated users to login', async () => {

    vi.spyOn(api, 'me').mockRejectedValue(
      new ApiError('Unauthorized', 401),
    );

    renderApp('/staff');

    expect(
      await screen.findByRole('heading', {
        name: 'Staff Portal Sign In',
      }),
    ).toBeTruthy();
  });


  it('opens the staff portal after successful login', async () => {

    vi.spyOn(api, 'me')
      .mockRejectedValueOnce(
        new ApiError('Unauthorized', 401),
      )
      .mockResolvedValue(staffSession);

    const login = vi
      .spyOn(api, 'login')
      .mockResolvedValue(staffSession);

    renderApp('/staff');

    const input =
      await screen.findByLabelText('Staff Password');

    fireEvent.change(input, {
      target: { value: 'TestPassword123!' },
    });

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Sign In',
      }),
    );

    expect(
      await screen.findByRole('heading', {
        name: 'Hospital Overview',
      }),
    ).toBeTruthy();

    expect(login).toHaveBeenCalledWith(
      'TestPassword123!',
    );
  });


  it('displays errors for invalid login credentials', async () => {

    vi.spyOn(api, 'me').mockRejectedValue(
      new ApiError('Unauthorized', 401),
    );

    vi.spyOn(api, 'login').mockRejectedValue(
      new ApiError('Incorrect staff password.', 401),
    );

    renderApp('/staff/login');

    const input =
      await screen.findByLabelText('Staff Password');

    fireEvent.change(input, {
      target: { value: 'wrong-password' },
    });

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Sign In',
      }),
    );

    expect(
      (await screen.findByRole('alert')).textContent,
    ).toContain('Incorrect staff password.');
  });


  it('allows authenticated staff to access the portal', async () => {

    vi.spyOn(api, 'me').mockResolvedValue(
      staffSession,
    );

    renderApp('/staff');

    expect(
      await screen.findByRole('heading', {
        name: 'Hospital Overview',
      }),
    ).toBeTruthy();
  });


  it('redirects to login after logout', async () => {

    vi.spyOn(api, 'me').mockResolvedValue(
      staffSession,
    );

    const logout = vi
      .spyOn(api, 'logout')
      .mockResolvedValue({ ok: true });

    renderApp('/staff');

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Sign Out',
      }),
    );

    expect(
      await screen.findByRole('heading', {
        name: 'Staff Portal Sign In',
      }),
    ).toBeTruthy();

    expect(logout).toHaveBeenCalledOnce();
  });


  it('shows a retry option when backend is unavailable', async () => {

    vi.spyOn(api, 'me').mockRejectedValue(
      new Error('Network error'),
    );

    renderApp('/staff');

    expect(
      await screen.findByRole('alert'),
    ).toBeTruthy();

    expect(
      screen.getByRole('button', {
        name: 'Retry',
      }),
    ).toBeTruthy();
  });

});
