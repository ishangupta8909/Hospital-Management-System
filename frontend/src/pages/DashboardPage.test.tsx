// @vitest-environment jsdom

import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react';

import { MemoryRouter }
  from 'react-router-dom';

import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest';

import { api } from '../api/client';

import { DashboardPage }
  from './DashboardPage';

import type { DashboardSummary }
  from '../types';


const testDashboard: DashboardSummary = {

  patients_total: 20,

  doctors_available: 3,
  doctors_total: 5,

  beds_available: 6,
  beds_occupied: 4,
  beds_total: 10,
  bed_occupancy_pct: 40,

  pending_admissions: 2,
  currently_admitted: 4,
  temporarily_out: 1,

  today_checkins: 3,

  pending_preview: [
    {
      id: 1,
      admission_no: 'ADM-TEST-001',
      patient_name: 'Test Pending Patient',
      submitted_at: '2027-01-02T10:00:00Z',
    },
  ],

  available_doctors: [
    {
      id: 1,
      full_name: 'Test Doctor',
      specialization: 'Cardiology',
      department_name: 'Cardiology',
      status: 'Available',
    },
  ],

  recent_movements: [
    {
      id: 1,
      admission_id: 2,
      admission_no: 'ADM-TEST-002',
      patient_name: 'Test Admitted Patient',
      event_type: 'Returned',
      event_time: '2027-01-02T11:00:00Z',
    },
  ],

};


function renderDashboard() {

  render(

    <MemoryRouter>
      <DashboardPage />
    </MemoryRouter>

  );

}


afterEach(() => {

  cleanup();

  vi.restoreAllMocks();

});


describe('Hospital Dashboard', () => {

  it('displays hospital metrics', async () => {

    vi.spyOn(api, 'getDashboard')
      .mockResolvedValue(testDashboard);

    renderDashboard();

    const pendingCard = await screen.findByRole(
      'region',
      {
        name: 'Pending Admissions',
      },
    );

    expect(
      within(pendingCard).getByText('2'),
    ).toBeTruthy();

    expect(
      screen.getByText('1 temporarily out'),
    ).toBeTruthy();

    expect(
      screen.getByRole('progressbar')
        .getAttribute('aria-valuenow'),
    ).toBe('40');

  });


  it('displays patient and doctor previews', async () => {

    vi.spyOn(api, 'getDashboard')
      .mockResolvedValue(testDashboard);

    renderDashboard();

    expect(
      await screen.findByText('Test Pending Patient'),
    ).toBeTruthy();

    expect(
      screen.getByText('Test Doctor'),
    ).toBeTruthy();

    expect(
      screen.getByText('Test Admitted Patient'),
    ).toBeTruthy();

    expect(
      screen.getByText('Returned'),
    ).toBeTruthy();

  });


  it('refreshes dashboard metrics', async () => {

    const getDashboard = vi.spyOn(
      api,
      'getDashboard',
    );

    getDashboard
      .mockResolvedValueOnce(testDashboard)
      .mockResolvedValueOnce({
        ...testDashboard,
        pending_admissions: 6,
      });

    renderDashboard();

    const pendingCard = await screen.findByRole(
      'region',
      {
        name: 'Pending Admissions',
      },
    );

    expect(
      within(pendingCard).getByText('2'),
    ).toBeTruthy();

    // Wait for the initial request to finish.

    const refreshButton = await screen.findByRole(
      'button',
      {
        name: 'Refresh dashboard',
      },
    );

    await waitFor(() => {
      expect(
        (refreshButton as HTMLButtonElement).disabled,
      ).toBe(false);
    });

    fireEvent.click(refreshButton);

    expect(
      await within(pendingCard).findByText('6'),
    ).toBeTruthy();

    expect(
      getDashboard,
    ).toHaveBeenCalledTimes(2);

  });


  it('displays empty preview states', async () => {

    vi.spyOn(api, 'getDashboard')
      .mockResolvedValue({
        ...testDashboard,
        pending_admissions: 0,
        doctors_available: 0,
        pending_preview: [],
        available_doctors: [],
        recent_movements: [],
      });

    renderDashboard();

    expect(
      await screen.findByText(
        'No pending admissions right now.',
      ),
    ).toBeTruthy();

    expect(
      screen.getByText(
        'No doctors currently marked available.',
      ),
    ).toBeTruthy();

    expect(
      screen.getByText(
        'No patient activity logged yet.',
      ),
    ).toBeTruthy();

  });


  it('displays API errors', async () => {

    vi.spyOn(api, 'getDashboard')
      .mockRejectedValue(
        new Error('Failed to load dashboard'),
      );

    renderDashboard();

    expect(
      await screen.findByRole('alert'),
    ).toBeTruthy();

    expect(
      screen.getByText(
        'Failed to load dashboard',
      ),
    ).toBeTruthy();

  });

});
