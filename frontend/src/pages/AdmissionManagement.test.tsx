// @vitest-environment jsdom

import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';

import { MemoryRouter } from 'react-router-dom';

import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest';

import { api } from '../api/client';
import { AdmissionsPage } from './AdmissionsPage';
import type { AdmissionSummary } from '../types';


const testAdmission: AdmissionSummary = {
  id: 1,
  admission_no: 'ADM-TEST-001',
  uhid: 'CLN-TEST-001',
  patient_name: 'Test Patient',
  patient_phone: '9999999999',
  status: 'Pending',

  attending_doctor_name: null,
  preferred_doctor_name: null,

  bed_label: null,
  ward_name: null,
  preferred_ward_name: null,

  reason_for_visit: 'Test admission request',

  submitted_at: '2027-01-02T10:00:00Z',
  admitted_at: null,
  discharged_at: null,
};


afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});


describe('Admission Management', () => {

  it('displays patient admission records', async () => {

    vi.spyOn(api, 'getAdmissions')
      .mockResolvedValue([testAdmission]);

    render(
      <MemoryRouter>
        <AdmissionsPage />
      </MemoryRouter>,
    );

    expect(
      await screen.findByText('Test Patient'),
    ).toBeTruthy();

    expect(
      screen.getByText('ADM-TEST-001'),
    ).toBeTruthy();
  });


  it('filters pending admissions', async () => {

    const getAdmissions = vi.spyOn(
      api,
      'getAdmissions',
    ).mockResolvedValue([testAdmission]);

    render(
      <MemoryRouter>
        <AdmissionsPage />
      </MemoryRouter>,
    );

    await screen.findByText('Test Patient');

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Pending',
      }),
    );

    await waitFor(() => {

      expect(
        getAdmissions,
      ).toHaveBeenCalledWith('Pending', '');

    });
  });


  it('searches admissions by patient name', async () => {

    const getAdmissions = vi.spyOn(
      api,
      'getAdmissions',
    ).mockResolvedValue([testAdmission]);

    render(
      <MemoryRouter>
        <AdmissionsPage />
      </MemoryRouter>,
    );

    await screen.findByText('Test Patient');

    fireEvent.change(
      screen.getByRole('searchbox'),
      {
        target: {
          value: 'Test Patient',
        },
      },
    );

    await waitFor(() => {

      expect(
        getAdmissions,
      ).toHaveBeenCalledWith(
        'All',
        'Test Patient',
      );

    });
  });


  it('displays an empty admission list', async () => {

    vi.spyOn(api, 'getAdmissions')
      .mockResolvedValue([]);

    render(
      <MemoryRouter>
        <AdmissionsPage />
      </MemoryRouter>,
    );

    expect(
      await screen.findByText(
        'No admissions found for this filter.',
      ),
    ).toBeTruthy();
  });

});
