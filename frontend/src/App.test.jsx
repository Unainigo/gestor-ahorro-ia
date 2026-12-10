import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

import App from "./App.jsx";
import { AuthProvider } from "../store/AuthContext.jsx";
import apiClient from "../services/apiClient.js";
import { AUTH_TOKEN_STORAGE_KEY } from "../utils/authStorage.js";

vi.mock("../services/apiClient.js", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
  setUnauthorizedHandler: vi.fn(() => () => {}),
}));

const USER = {
  id: "user-uuid",
  email: "ana@example.com",
  first_name: "Ana",
  last_name: "García",
  is_active: true,
};

function renderAt(path = "/") {
  return render(
    <MemoryRouter
      initialEntries={[path]}
      future={{
        v7_startTransition: true,
        v7_relativeSplatPath: true,
      }}
    >
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
}

async function fillLogin(user) {
  await user.type(
    screen.getByRole("textbox", { name: "Correo electrónico" }),
    USER.email,
  );
  await user.type(screen.getByLabelText("Contraseña"), "password-segura");
}

async function fillRegistration(user, confirmation = "password-segura") {
  await user.type(screen.getByLabelText("Nombre"), "Ana");
  await user.type(screen.getByLabelText("Apellidos"), "García");
  await user.type(screen.getByLabelText("Correo electrónico"), USER.email);
  await user.type(screen.getByLabelText("Contraseña"), "password-segura");
  await user.type(
    screen.getByLabelText("Confirmar contraseña"),
    confirmation,
  );
}

describe("F01 authentication and routing", () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.resetAllMocks();
  });

  it("shows login for a visitor without a token", async () => {
    renderAt("/");

    expect(
      await screen.findByRole("heading", { name: "Iniciar sesión" }),
    ).toBeInTheDocument();
    expect(apiClient.get).not.toHaveBeenCalled();
  });

  it("redirects unknown public routes to login", async () => {
    renderAt("/ruta-inexistente");

    expect(
      await screen.findByRole("heading", { name: "Iniciar sesión" }),
    ).toBeInTheDocument();
  });

  it("logs in, stores only the token, and navigates to the dashboard", async () => {
    const user = userEvent.setup();
    apiClient.post.mockResolvedValueOnce({
      data: { access_token: "jwt-test-token", token_type: "bearer" },
    });
    apiClient.get.mockResolvedValueOnce({ data: USER });
    renderAt("/login");

    await fillLogin(user);
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(
      await screen.findByRole("heading", { name: "Hola, Ana" }),
    ).toBeInTheDocument();
    expect(
      window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY),
    ).toBe("jwt-test-token");
    expect(window.localStorage.length).toBe(1);
    expect(apiClient.post).toHaveBeenCalledWith(
      "/auth/login",
      { email: USER.email, password: "password-segura" },
      { skipAuth: true, skipAuthRedirect: true },
    );
    expect(apiClient.get).toHaveBeenCalledWith("/users/me");
  });

  it("shows a friendly message after a rejected login", async () => {
    const user = userEvent.setup();
    apiClient.post.mockRejectedValueOnce({
      response: { status: 401 },
    });
    renderAt("/login");

    await fillLogin(user);
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(
      await screen.findByRole("alert"),
    ).toHaveTextContent("El correo o la contraseña no son correctos.");
    expect(screen.getByRole("heading", { name: "Iniciar sesión" }))
      .toBeInTheDocument();
    expect(window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)).toBeNull();
  });

  it("registers and automatically performs login and user restoration", async () => {
    const user = userEvent.setup();
    apiClient.post.mockImplementation((url) => {
      if (url === "/auth/register") return Promise.resolve({ data: USER });
      return Promise.resolve({
        data: { access_token: "registered-jwt", token_type: "bearer" },
      });
    });
    apiClient.get.mockResolvedValueOnce({ data: USER });
    renderAt("/register");

    await fillRegistration(user);
    await user.click(screen.getByRole("button", { name: "Crear cuenta" }));

    expect(
      await screen.findByRole("heading", { name: "Hola, Ana" }),
    ).toBeInTheDocument();
    expect(apiClient.post.mock.calls.map(([url]) => url)).toEqual([
      "/auth/register",
      "/auth/login",
    ]);
    expect(apiClient.get).toHaveBeenCalledWith("/users/me");
    expect(window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)).toBe(
      "registered-jwt",
    );
    expect(window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)).not.toContain(
      "password-segura",
    );
  });

  it("shows password confirmation validation without sending registration", async () => {
    const user = userEvent.setup();
    renderAt("/register");

    await fillRegistration(user, "otra-password");
    await user.click(screen.getByRole("button", { name: "Crear cuenta" }));

    expect(
      screen.getByText("Las contraseñas no coinciden."),
    ).toBeInTheDocument();
    expect(apiClient.post).not.toHaveBeenCalled();
  });

  it("offers login when registration succeeds but automatic login fails", async () => {
    const user = userEvent.setup();
    apiClient.post
      .mockResolvedValueOnce({ data: USER })
      .mockRejectedValueOnce({ response: { status: 401 } });
    renderAt("/register");

    await fillRegistration(user);
    await user.click(screen.getByRole("button", { name: "Crear cuenta" }));

    expect(
      await screen.findByRole("alert"),
    ).toHaveTextContent(
      "La cuenta se creó, pero no se pudo iniciar sesión automáticamente.",
    );
    expect(
      screen.getByRole("link", { name: "Ir a iniciar sesión" }),
    ).toHaveAttribute("href", "/login");
    expect(window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)).toBeNull();
  });

  it("restores a saved session through the current-user endpoint", async () => {
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "saved-jwt");
    apiClient.get.mockResolvedValueOnce({ data: USER });

    renderAt("/");

    expect(
      await screen.findByRole("heading", { name: "Hola, Ana" }),
    ).toBeInTheDocument();
    expect(apiClient.get).toHaveBeenCalledWith("/users/me");
  });

  it("clears an invalid saved token and returns to login", async () => {
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "expired-jwt");
    apiClient.get.mockRejectedValueOnce({
      response: { status: 401 },
    });

    renderAt("/");

    expect(
      await screen.findByRole("heading", { name: "Iniciar sesión" }),
    ).toBeInTheDocument();
    expect(window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)).toBeNull();
  });

  it.each(["/login", "/register"])(
    "redirects an authenticated user away from %s",
    async (path) => {
      window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "saved-jwt");
      apiClient.get.mockResolvedValueOnce({ data: USER });

      renderAt(path);

      expect(
        await screen.findByRole("heading", { name: "Hola, Ana" }),
      ).toBeInTheDocument();
      expect(
        screen.queryByRole("heading", { name: "Crear cuenta" }),
      ).not.toBeInTheDocument();
      expect(
        screen.queryByRole("heading", { name: "Iniciar sesión" }),
      ).not.toBeInTheDocument();
    },
  );

  it("does not render a protected page while restoring the session", async () => {
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "saved-jwt");
    let resolveCurrentUser;
    apiClient.get.mockReturnValueOnce(
      new Promise((resolve) => {
        resolveCurrentUser = resolve;
      }),
    );

    renderAt("/");

    expect(screen.getByRole("status")).toHaveTextContent(
      "Comprobando la sesión...",
    );
    expect(
      screen.queryByText("Tu sesión se ha iniciado correctamente."),
    ).not.toBeInTheDocument();

    await act(async () => {
      resolveCurrentUser({ data: USER });
    });

    expect(
      await screen.findByRole("heading", { name: "Hola, Ana" }),
    ).toBeInTheDocument();
  });

  it("logs out locally and navigates to login", async () => {
    const user = userEvent.setup();
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "saved-jwt");
    apiClient.get.mockResolvedValueOnce({ data: USER });
    renderAt("/");

    await screen.findByRole("heading", { name: "Hola, Ana" });
    await user.click(screen.getByRole("button", { name: "Cerrar sesión" }));

    expect(
      await screen.findByRole("heading", { name: "Iniciar sesión" }),
    ).toBeInTheDocument();
    expect(window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)).toBeNull();
    expect(apiClient.post).not.toHaveBeenCalled();
  });

  it("shows the authenticated user's first name on the dashboard", async () => {
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "saved-jwt");
    apiClient.get.mockResolvedValueOnce({ data: USER });

    renderAt("/");

    expect(
      await screen.findByRole("heading", { name: "Hola, Ana" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Ana García")).toBeInTheDocument();
    expect(screen.getByText(USER.email)).toBeInTheDocument();
  });

  it("exposes the final six destinations without unfinished product areas", async () => {
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "saved-jwt");
    apiClient.get.mockResolvedValueOnce({ data: USER });

    renderAt("/");

    await screen.findByRole("heading", { name: "Hola, Ana" });
    for (const forbiddenLabel of [
      "Datasets",
      "Entrenamiento",
      "Modelos ML",
      "Rule Engine",
      "Corrección de categorías",
      "Perfil editable",
      "Objetivos",
    ]) {
      expect(screen.queryByText(forbiddenLabel)).not.toBeInTheDocument();
    }
    for (const [label, href] of [
      ["Inicio", "/"],
      ["Cuentas", "/accounts"],
      ["Movimientos", "/transactions"],
      ["Previsiones", "/forecast"],
      ["Recomendaciones", "/recommendations"],
      ["Perfil", "/profile"],
    ]) {
      expect(screen.getByRole("link", { name: label })).toHaveAttribute(
        "href",
        href,
      );
    }
  });

  it.each(["/forecast", "/recommendations", "/profile"])(
    "protects the F03 route %s",
    async (path) => {
      renderAt(path);
      expect(
        await screen.findByRole("heading", { name: "Iniciar sesión" }),
      ).toBeInTheDocument();
    },
  );

  it.each([
    ["/forecast", "Previsiones"],
    ["/recommendations", "Recomendaciones"],
    ["/profile", "Perfil"],
  ])("registers the protected F03 route %s", async (path, title) => {
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "saved-jwt");
    apiClient.get.mockResolvedValueOnce({ data: USER });

    renderAt(path);

    expect(await screen.findByRole("heading", { name: title })).toBeInTheDocument();
  });
});
