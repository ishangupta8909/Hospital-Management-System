// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";

import { DoctorsPage } from "./DoctorsPage";

import { api } from "../api/client";

import type { Department, Doctor } from "../types";

const department: Department = {
  id: 1,
  name: "Cardiology",
  is_active: true,
};

const doctor: Doctor = {
  id: 1,
  full_name: "Dr. Example Kumar",
  specialization: "Cardiology",
  qualification: "MBBS, MD",
  registration_no: "DEMO-1001",
  phone: "",
  consultation_fee: "1200.00",
  department_id: 1,
  department_name: "Cardiology",
  status: "Available",
  is_active: true,
  schedules: [
    {
      id: 1,
      day_of_week: 0,
      start_time: "09:00",
      end_time: "13:00",
      notes: "Morning OPD",
    },
  ],
};

beforeEach(() => {
  vi.spyOn(api, "getDoctors").mockResolvedValue([doctor]);

  vi.spyOn(api, "getDepartments").mockResolvedValue([department]);
});

afterEach(() => {
  cleanup();

  vi.restoreAllMocks();
});

describe("Doctor management", () => {
  it("renders existing doctors", async () => {
    render(<DoctorsPage />);

    expect(
      await screen.findByRole("heading", {
        name: doctor.full_name,
      }),
    ).toBeTruthy();
  });

  it("opens the doctor registration modal", async () => {
    render(<DoctorsPage />);

    await screen.findByRole("heading", {
      name: doctor.full_name,
    });

    fireEvent.click(
      screen.getByRole("button", {
        name: "Add Doctor",
      }),
    );

    expect(
      screen.getByRole("heading", {
        name: "Add New Doctor",
      }),
    ).toBeTruthy();
  });

  it("updates doctor availability", async () => {
    const updateStatus = vi.spyOn(api, "updateDoctorStatus").mockResolvedValue({
      ...doctor,
      status: "On Leave",
    });

    render(<DoctorsPage />);

    await screen.findByRole("heading", {
      name: doctor.full_name,
    });

    fireEvent.click(
      screen.getByRole("button", {
        name: "On Leave",
      }),
    );

    await waitFor(() => {
      expect(updateStatus).toHaveBeenCalledWith(doctor.id, "On Leave");

      expect(
        screen
          .getByRole("button", {
            name: "On Leave",
          })
          .getAttribute("aria-pressed"),
      ).toBe("true");
    });
  });

  it("creates a new department", async () => {
    const createDepartment = vi
      .spyOn(api, "createDepartment")
      .mockResolvedValue({
        id: 2,
        name: "Neurology",
        is_active: true,
      });

    render(<DoctorsPage />);

    await screen.findByRole("heading", {
      name: doctor.full_name,
    });

    fireEvent.change(screen.getByLabelText("Add New Department"), {
      target: {
        value: "Neurology",
      },
    });

    fireEvent.click(
      screen.getByRole("button", {
        name: "+ Add Department",
      }),
    );

    await waitFor(() => {
      expect(createDepartment).toHaveBeenCalledWith("Neurology");
    });
  });

  it("registers a new doctor", async () => {
    const createDoctor = vi.spyOn(api, "createDoctor").mockResolvedValue({
      ...doctor,
      id: 2,
      full_name: "Dr. New Doctor",
    });

    render(<DoctorsPage />);

    await screen.findByRole("heading", {
      name: doctor.full_name,
    });

    fireEvent.click(
      screen.getByRole("button", {
        name: "Add Doctor",
      }),
    );

    fireEvent.change(screen.getByLabelText("Full Name *"), {
      target: {
        value: "Dr. New Doctor",
      },
    });

    fireEvent.change(screen.getByLabelText("Specialization *"), {
      target: {
        value: "Cardiology",
      },
    });

    fireEvent.click(
      screen.getByRole("button", {
        name: "Create Doctor",
      }),
    );

    await waitFor(() => {
      expect(createDoctor).toHaveBeenCalledWith(
        expect.objectContaining({
          full_name: "Dr. New Doctor",
          specialization: "Cardiology",
          department_id: 1,
        }),
      );
    });
  });

  it("displays API connection errors", async () => {
    vi.mocked(api.getDoctors).mockRejectedValue(
      new Error("Unable to load doctors"),
    );

    render(<DoctorsPage />);

    expect(await screen.findByText("Unable to load doctors")).toBeTruthy();
  });
});
