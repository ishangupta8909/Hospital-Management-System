// @vitest-environment jsdom

import {
  afterEach,
  beforeEach,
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
  waitFor,
  within,
} from '@testing-library/react';

import { WardsPage } from './WardsPage';
import { api } from '../api/client';

import type { Bed, Ward } from '../types';


const bed: Bed = {
  id: 1,
  ward_id: 1,
  ward_name: 'General Ward',
  room_no: '101',
  bed_label: 'A',
  status: 'Available',
  is_active: true,
  current_admission_id: null,
  current_patient_name: null,
};


const ward: Ward = {
  id: 1,
  name: 'General Ward',
  ward_type: 'General',
  floor: 'Ground Floor',
  daily_rate: '1500.00',
  is_active: true,
  beds: [bed],
};


beforeEach(() => {

  vi.spyOn(api, 'getWards')
    .mockResolvedValue([ward]);

});


afterEach(() => {

  cleanup();

  vi.restoreAllMocks();

});


describe('Ward and bed management', () => {

  it('displays registered wards', async () => {

    render(<WardsPage />);

    expect(
      await screen.findByRole('heading', {
        name: 'General Ward',
      }),
    ).toBeTruthy();

    expect(
      screen.getByText('101-A'),
    ).toBeTruthy();

  });


  it('displays the available bed count', async () => {

    render(<WardsPage />);

    expect(
      await screen.findByText('1 / 1 Available'),
    ).toBeTruthy();

  });


  it('creates a new ward', async () => {

    const createWard = vi
      .spyOn(api, 'createWard')
      .mockResolvedValue({
        ...ward,
        id: 2,
        name: 'Maternity Ward',
        beds: [],
      });

    render(<WardsPage />);

    await screen.findByRole('heading', {
      name: 'General Ward',
    });

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Add Ward',
      }),
    );

    const dialog = screen.getByRole('dialog', {
      name: 'Add New Ward',
    });

    fireEvent.change(
      within(dialog).getByLabelText('Ward Name *'),
      {
        target: {
          value: 'Maternity Ward',
        },
      },
    );

    fireEvent.click(
      within(dialog).getByRole('button', {
        name: 'Create Ward',
      }),
    );

    await waitFor(() => {

      expect(createWard).toHaveBeenCalledWith(
        expect.objectContaining({
          name: 'Maternity Ward',
        }),
      );

    });

  });


  it('registers a new bed', async () => {

    const createBed = vi
      .spyOn(api, 'createBed')
      .mockResolvedValue({
        ...bed,
        id: 2,
        room_no: '102',
        bed_label: 'B',
      });

    render(<WardsPage />);

    await screen.findByRole('heading', {
      name: 'General Ward',
    });

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Add Bed',
      }),
    );

    const dialog = screen.getByRole('dialog', {
      name: 'Add New Bed',
    });

    fireEvent.change(
      within(dialog).getByLabelText('Room No. *'),
      {
        target: { value: '102' },
      },
    );

    fireEvent.change(
      within(dialog).getByLabelText('Bed Label *'),
      {
        target: { value: 'B' },
      },
    );

    fireEvent.click(
      within(dialog).getByRole('button', {
        name: 'Add Bed',
      }),
    );

    await waitFor(() => {

      expect(createBed).toHaveBeenCalledWith({
        ward_id: 1,
        room_no: '102',
        bed_label: 'B',
      });

    });

  });


  it('displays loading errors', async () => {

    vi.mocked(api.getWards).mockRejectedValue(
      new Error('Failed to load wards'),
    );

    render(<WardsPage />);

    expect(
      await screen.findByText('Failed to load wards'),
    ).toBeTruthy();

  });

});