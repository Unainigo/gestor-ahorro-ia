import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../hooks/useAuth.js";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function registrationErrorMessage(error) {
  if (error?.code === "AUTO_LOGIN_FAILED") {
    return "La cuenta se creó, pero no se pudo iniciar sesión automáticamente.";
  }
  if (error?.response?.status === 409) {
    return "Ya existe una cuenta con ese correo electrónico.";
  }
  return "No se pudo crear la cuenta. Comprueba los datos e inténtalo de nuevo.";
}

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [values, setValues] = useState({
    first_name: "",
    last_name: "",
    email: "",
    password: "",
    password_confirmation: "",
  });
  const [errors, setErrors] = useState({});
  const [errorMessage, setErrorMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmation, setShowConfirmation] = useState(false);
  const autoLoginFailed = errorMessage && errors.autoLoginFailed;

  function updateField(event) {
    const { name, value } = event.target;
    setValues((current) => ({ ...current, [name]: value }));
    setErrors((current) => ({ ...current, [name]: "" }));
    setErrorMessage("");
  }

  function validate() {
    const nextErrors = {};
    const firstName = values.first_name.trim();
    const lastName = values.last_name.trim();
    const email = values.email.trim();

    if (firstName.length < 2 || firstName.length > 100) {
      nextErrors.first_name = "El nombre debe tener entre 2 y 100 caracteres.";
    }
    if (lastName.length < 2 || lastName.length > 100) {
      nextErrors.last_name =
        "Los apellidos deben tener entre 2 y 100 caracteres.";
    }
    if (!EMAIL_PATTERN.test(email)) {
      nextErrors.email = "Introduce un correo electrónico válido.";
    }
    if (values.password.length < 8 || values.password.length > 128) {
      nextErrors.password =
        "La contraseña debe tener entre 8 y 128 caracteres.";
    }
    if (values.password !== values.password_confirmation) {
      nextErrors.password_confirmation = "Las contraseñas no coinciden.";
    }
    return nextErrors;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage("");
    const validationErrors = validate();
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    setIsSubmitting(true);
    try {
      await register({
        first_name: values.first_name.trim(),
        last_name: values.last_name.trim(),
        email: values.email.trim(),
        password: values.password,
      });
      navigate("/", { replace: true });
    } catch (error) {
      setErrorMessage(registrationErrorMessage(error));
      if (error?.code === "AUTO_LOGIN_FAILED") {
        setErrors({ autoLoginFailed: true });
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card" aria-labelledby="register-title">
        <p className="eyebrow">Gestor Ahorro IA</p>
        <h1 id="register-title">Crear cuenta</h1>
        <p className="auth-intro">
          Regístrate para acceder a tu espacio personal.
        </p>

        {errorMessage && (
          <div className="form-alert form-alert--error" role="alert">
            <p>{errorMessage}</p>
            {autoLoginFailed && (
              <Link to="/login">Ir a iniciar sesión</Link>
            )}
          </div>
        )}

        <form className="form-stack" onSubmit={handleSubmit} noValidate>
          <div className="field">
            <label htmlFor="register-first-name">Nombre</label>
            <input
              autoComplete="given-name"
              id="register-first-name"
              name="first_name"
              type="text"
              minLength={2}
              maxLength={100}
              required
              aria-invalid={Boolean(errors.first_name)}
              aria-describedby={
                errors.first_name ? "register-first-name-error" : undefined
              }
              value={values.first_name}
              onChange={updateField}
            />
            {errors.first_name && (
              <span className="field-error" id="register-first-name-error">
                {errors.first_name}
              </span>
            )}
          </div>

          <div className="field">
            <label htmlFor="register-last-name">Apellidos</label>
            <input
              autoComplete="family-name"
              id="register-last-name"
              name="last_name"
              type="text"
              minLength={2}
              maxLength={100}
              required
              aria-invalid={Boolean(errors.last_name)}
              aria-describedby={
                errors.last_name ? "register-last-name-error" : undefined
              }
              value={values.last_name}
              onChange={updateField}
            />
            {errors.last_name && (
              <span className="field-error" id="register-last-name-error">
                {errors.last_name}
              </span>
            )}
          </div>

          <div className="field">
            <label htmlFor="register-email">Correo electrónico</label>
            <input
              autoComplete="email"
              id="register-email"
              name="email"
              type="email"
              required
              aria-invalid={Boolean(errors.email)}
              aria-describedby={
                errors.email ? "register-email-error" : undefined
              }
              value={values.email}
              onChange={updateField}
            />
            {errors.email && (
              <span className="field-error" id="register-email-error">
                {errors.email}
              </span>
            )}
          </div>

          <div className="field">
            <label htmlFor="register-password">Contraseña</label>
            <div className="password-field">
              <input
                autoComplete="new-password"
                id="register-password"
                name="password"
                type={showPassword ? "text" : "password"}
                minLength={8}
                maxLength={128}
                required
                aria-invalid={Boolean(errors.password)}
                aria-describedby={
                  errors.password ? "register-password-error" : undefined
                }
                value={values.password}
                onChange={updateField}
              />
              <button
                className="password-toggle"
                type="button"
                aria-label={
                  showPassword ? "Ocultar contraseña" : "Mostrar contraseña"
                }
                aria-pressed={showPassword}
                onClick={() => setShowPassword((visible) => !visible)}
              >
                {showPassword ? "Ocultar" : "Mostrar"}
              </button>
            </div>
            {errors.password && (
              <span className="field-error" id="register-password-error">
                {errors.password}
              </span>
            )}
          </div>

          <div className="field">
            <label htmlFor="register-password-confirmation">
              Confirmar contraseña
            </label>
            <div className="password-field">
              <input
                autoComplete="new-password"
                id="register-password-confirmation"
                name="password_confirmation"
                type={showConfirmation ? "text" : "password"}
                required
                aria-invalid={Boolean(errors.password_confirmation)}
                aria-describedby={
                  errors.password_confirmation
                    ? "register-password-confirmation-error"
                    : undefined
                }
                value={values.password_confirmation}
                onChange={updateField}
              />
              <button
                className="password-toggle"
                type="button"
                aria-label={
                  showConfirmation
                    ? "Ocultar confirmación de contraseña"
                    : "Mostrar confirmación de contraseña"
                }
                aria-pressed={showConfirmation}
                onClick={() => setShowConfirmation((visible) => !visible)}
              >
                {showConfirmation ? "Ocultar" : "Mostrar"}
              </button>
            </div>
            {errors.password_confirmation && (
              <span
                className="field-error"
                id="register-password-confirmation-error"
              >
                {errors.password_confirmation}
              </span>
            )}
          </div>

          <button className="button button--primary" disabled={isSubmitting}>
            {isSubmitting ? "Creando cuenta..." : "Crear cuenta"}
          </button>
        </form>

        <p className="auth-footer">
          ¿Ya tienes cuenta? <Link to="/login">Iniciar sesión</Link>
        </p>
      </section>
    </main>
  );
}
