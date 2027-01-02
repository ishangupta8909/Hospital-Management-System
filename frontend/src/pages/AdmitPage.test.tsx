// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor }
  from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi }
  from 'vitest';

import { api } from '../api/client';
import { AdmitPage } from './AdmitPage';


afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});


describe('Public admission form', () => {

  function renderAdmissionPage() {
    vi.spyOn(api, 'getPublicMetadata')
      .mockResolvedValue({
        clinic_name: 'Test Hospital',
        clinic_address: 'Test Address',
        clinic_phone: '9999999999',
        clinic_email: 'hospital@example.com',
        consent_text: 'Test consent declaration',
        consent_version: 'v1.0',
        doctors: [],
        wards: [],
      });

    vi.spyOn(window, 'scrollTo')
      .mockImplementation(() => {});

    render(
      <MemoryRouter>
        <AdmitPage />
      </MemoryRouter>,
    );
  }

  it('renders the patient admission form', async () => {
    renderAdmissionPage();

    expect(
      await screen.findByText('Test Hospital'),
    ).toBeTruthy();

    expect(
      screen.getByPlaceholderText('e.g., Aarav Sharma'),
    ).toBeTruthy();
  });

  it('prevents moving forward without patient details', async () => {
    renderAdmissionPage();

    await screen.findByText('Test Hospital');

    fireEvent.click(
      screen.getByRole('button', { name: /next/i }),
    );

    expect(
      screen.getByText(
        'Please enter the patient full name.',
      ),
    ).toBeTruthy();
  });

  it('submits a completed admission form', async () => {

    const submit = vi.spyOn(
      api,
      'submitPublicAdmission',
    ).mockResolvedValue({
      admission_no: 'ADM-TEST-001',
      uhid: 'CLN-TEST-001',
      patient_name: 'Test Patient',
      status: 'Pending',
      submitted_at: '2027-01-02T10:00:00Z',
      message: 'Admission submitted successfully.',
    });

    renderAdmissionPage();

    await screen.findByText('Test Hospital');

    // Patient details

    fireEvent.change(
      screen.getByPlaceholderText('e.g., Aarav Sharma'),
      { target: { value: 'Test Patient' } },
    );

    fireEvent.change(
      screen.getByPlaceholderText('+91 98765 43210'),
      { target: { value: '9999999999' } },
    );

    fireEvent.change(
      screen.getByPlaceholderText(
        'House/Flat no., Street, City, PIN',
      ),
      { target: { value: 'Test Address' } },
    );

    fireEvent.click(
      screen.getByRole('button', { name: /next/i }),
    );

    // Emergency contact

    fireEvent.change(
      screen.getByPlaceholderText(
        'Full name of family member or attendant',
      ),
      { target: { value: 'Test Guardian' } },
    );

    fireEvent.change(
      screen.getByPlaceholderText('+91 98765 00001'),
      { target: { value: '9999999998' } },
    );

    fireEvent.click(
      screen.getByRole('button', { name: /next/i }),
    );

    // Medical information

    fireEvent.change(
      screen.getByPlaceholderText(
        'Describe your main symptoms, complaint, or planned procedure...',
      ),
      { target: { value: 'Test admission request' } },
    );

    fireEvent.click(
      screen.getByRole('button', { name: /next/i }),
    );

    // Doctor and ward are optional

    fireEvent.click(
      screen.getByRole('button', { name: /next/i }),
    );

    // Consent

    fireEvent.click(
      screen.getByRole('checkbox'),
    );

    fireEvent.click(
      screen.getByRole('button', {
        name: /submit admission form/i,
      }),
    );

    await waitFor(() => {
      expect(submit).toHaveBeenCalledTimes(1);
    });

    const submittedForm = submit.mock.calls[0][0];

    expect(
      submittedForm.get('consent_version'),
    ).toBe('v1.0');

    expect(
      submittedForm.get('consent_accepted'),
    ).toBe('true');

    expect(
      await screen.findByText(
        'Admission Form Submitted',
      ),
    ).toBeTruthy();

    expect(
      screen.getByText('ADM-TEST-001'),
    ).toBeTruthy();

    // Verify shared kiosk can start a fresh form

    fireEvent.click(
      screen.getByRole('button', {
        name: /start new patient form/i,
      }),
    );

    const nameInput = await screen.findByPlaceholderText(
      'e.g., Aarav Sharma',
    );

    expect(
      (nameInput as HTMLInputElement).value,
    ).toBe('');
  });
});