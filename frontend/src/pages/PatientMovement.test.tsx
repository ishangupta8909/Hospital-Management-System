// @vitest-environment jsdom

import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';

import {
  MemoryRouter,
  Route,
  Routes,
} from 'react-router-dom';

import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest';

import { api } from '../api/client';

import { AdmissionDetailPage }
  from './AdmissionDetailPage';

import type {
  AdmissionDetail,
  PatientPresence,
} from '../types';


function makeAdmission(
  presence: PatientPresence,
): AdmissionDetail {

  return {
    id: 1,
    admission_no: 'ADM-TEST-001',
    status: 'Admitted',

    presence_status: presence,

    patient: {
      id: 1,
      uhid: 'CLN-TEST-001',
      full_name: 'Test Patient',
      date_of_birth: null,
      age_years: 34,
      gender: 'Male',
      blood_group: 'O+',
      phone: '9999999999',
      email: '',
      address: 'Test Address',
      emergency_contact_name: 'Test Guardian',
      emergency_contact_relation: 'Parent',
      emergency_contact_phone: '9999999998',
    },

    preferred_doctor_id: null,
    preferred_doctor_name: null,

    attending_doctor_id: 1,
    attending_doctor_name: 'Test Doctor',

    preferred_ward_id: null,
    preferred_ward_name: null,

    bed_id: 1,
    bed_label: 'A',
    room_no: '101',
    ward_name: 'General Ward',

    reason_for_visit: 'Test admission',
    allergies: 'None reported',
    medical_history: 'None reported',
    current_medications: 'None reported',

    signer_name: 'Test Patient',
    signer_relation: 'Self',
    consent_version: 'v1.0',

    consent_accepted_at:
      '2027-01-02T10:00:00Z',

    submitted_at:
      '2027-01-02T10:00:00Z',

    admitted_at:
      '2027-01-02T10:15:00Z',

    discharged_at: null,

    staff_notes: '',

    movements: [],
  };
}


function renderPage(
  initial: AdmissionDetail,
  latest: AdmissionDetail = initial,
) {

  vi.spyOn(api, 'getAdmission')
    .mockResolvedValue(latest)
    .mockResolvedValueOnce(initial);

  vi.spyOn(api, 'getDoctors')
    .mockResolvedValue([]);

  vi.spyOn(api, 'getBeds')
    .mockResolvedValue([]);

  render(

    <MemoryRouter
      initialEntries={['/staff/admissions/1']}
    >

      <Routes>

        <Route
          path="/staff/admissions/:id"
          element={<AdmissionDetailPage />}
        />

      </Routes>

    </MemoryRouter>

  );
}


afterEach(() => {

  cleanup();

  vi.restoreAllMocks();

});


describe('Patient movement management', () => {

  it('displays current patient presence', async () => {

    renderPage(
      makeAdmission('In Ward')
    );

    expect(
      await screen.findByText('In Ward'),
    ).toBeTruthy();

    expect(
      screen.getByRole('button', {
        name: 'Record Temp Out',
      }),
    ).toBeTruthy();

  });


  it('records temporary departure', async () => {

    const updated = makeAdmission(
      'Temporarily Out'
    );

    updated.movements = [
      {
        id: 1,
        admission_id: 1,
        event_type: 'Temp Out',
        event_time: '2027-01-02T11:00:00Z',
        from_bed_label: null,
        to_bed_label: null,
        notes: 'Diagnostic appointment',
      },
    ];

    const addMovement = vi.spyOn(
      api,
      'addMovement',
    ).mockResolvedValue(updated);

    renderPage(
      makeAdmission('In Ward')
    );

    await screen.findByText('In Ward');

    fireEvent.change(
      screen.getByLabelText(
        'Movement Notes (Optional)',
      ),
      {
        target: {
          value: 'Diagnostic appointment',
        },
      },
    );

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Record Temp Out',
      }),
    );

    await waitFor(() => {

      expect(addMovement)
        .toHaveBeenCalledWith(
          1,
          'Temp Out',
          'Diagnostic appointment',
        );

    });

    expect(
      await screen.findByText('Temporarily Out'),
    ).toBeTruthy();

    expect(
      screen.getByRole('button', {
        name: 'Record Return',
      }),
    ).toBeTruthy();

    expect(
      screen.getByText('Diagnostic appointment'),
    ).toBeTruthy();

  });


  it('records patient return', async () => {

    const addMovement = vi.spyOn(
      api,
      'addMovement',
    ).mockResolvedValue(
      makeAdmission('In Ward')
    );

    renderPage(
      makeAdmission('Temporarily Out')
    );

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Record Return',
      }),
    );

    await waitFor(() => {

      expect(addMovement)
        .toHaveBeenCalledWith(
          1,
          'Returned',
          '',
        );

    });

    expect(
      await screen.findByText('In Ward'),
    ).toBeTruthy();

  });


  it('refreshes presence when a duplicate movement is rejected', async () => {

    vi.spyOn(api, 'addMovement')
      .mockRejectedValue(
        new Error(
          'Patient is already temporarily out.',
        ),
      );

    renderPage(
      makeAdmission('In Ward'),
      makeAdmission('Temporarily Out'),
    );

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Record Temp Out',
      }),
    );

    expect(
      await screen.findByText(
        'Patient is already temporarily out.',
      ),
    ).toBeTruthy();

    expect(
      await screen.findByText('Temporarily Out'),
    ).toBeTruthy();

  });

});