import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import Profile from "./Profile.jsx";

const { logoutMock, userMock } = vi.hoisted(() => ({
  logoutMock: vi.fn(),
  userMock: {
    first_name: "Ana",
    last_name: "García",
    email: "ana@example.com",
    is_active: true,
  },
}));
vi.mock("../hooks/useAuth.js", () => ({
  useAuth: () => ({ user: userMock, logout: logoutMock }),
}));

function renderProfile() {
  return render(
    <MemoryRouter initialEntries={["/profile"]}>
      <Routes>
        <Route path="/profile" element={<Profile />} />
        <Route path="/login" element={<h1>Iniciar sesión</h1>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("Profile page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    userMock.is_active = true;
  });

  it("shows initials, read-only user details and account status", () => {
    renderProfile();

    expect(screen.getByText("AG")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Ana García" })).toBeInTheDocument();
    expect(screen.getByText("ana@example.com")).toBeInTheDocument();
    expect(screen.getByText("Activo")).toBeInTheDocument();
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /editar|cambiar/i })).not.toBeInTheDocument();
  });

  it("shows an inactive status without offering profile editing", () => {
    userMock.is_active = false;
    render(
      <MemoryRouter>
        <Profile />
      </MemoryRouter>,
    );
    expect(screen.getByText("Inactivo")).toBeInTheDocument();
    expect(screen.queryByText("Editar perfil")).not.toBeInTheDocument();
  });

  it("logs out through AuthContext and navigates to login", async () => {
    const user = userEvent.setup();
    renderProfile();

    await user.click(screen.getByRole("button", { name: "Cerrar sesión" }));

    expect(logoutMock).toHaveBeenCalledTimes(1);
    expect(
      await screen.findByRole("heading", { name: "Iniciar sesión" }),
    ).toBeInTheDocument();
  });
});
