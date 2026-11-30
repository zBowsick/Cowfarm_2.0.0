import { useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import Header from "../components/Header";
import FontControls from "../components/FontControls";
import { authApi } from "../lib/api";
import { usePageStyle } from "../hooks/usePageStyle";

export default function RecuperarPassword() {
  usePageStyle("/styles/styles-index.css");
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const token = params.get("token") || "";
  const restableciendo = pathname === "/restablecer";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmacion, setConfirmacion] = useState("");
  const [mensaje, setMensaje] = useState({ text: "", type: "success" });
  const [cargando, setCargando] = useState(false);
  const [listo, setListo] = useState(false);

  const solicitarEnlace = async (e) => {
    e.preventDefault();
    setMensaje({ text: "", type: "success" });
    setCargando(true);
    try {
      await authApi.recuperar(email.trim());
      setListo(true);
      setMensaje({
        text: "Si el correo está registrado, te enviamos un enlace para restablecer tu contraseña. Revisa también la carpeta de spam.",
        type: "success",
      });
    } catch (err) {
      setMensaje({ text: err.message, type: "error" });
    } finally {
      setCargando(false);
    }
  };

  const guardarPassword = async (e) => {
    e.preventDefault();
    if (password.length < 6) {
      setMensaje({ text: "La contraseña debe tener al menos 6 caracteres.", type: "error" });
      return;
    }
    if (password !== confirmacion) {
      setMensaje({ text: "Las contraseñas no coinciden.", type: "error" });
      return;
    }
    setMensaje({ text: "", type: "success" });
    setCargando(true);
    try {
      await authApi.restablecer(token, password);
      setListo(true);
      setMensaje({ text: "¡Listo! Tu contraseña se actualizó. Ya puedes iniciar sesión.", type: "success" });
      setTimeout(() => navigate("/"), 2500);
    } catch (err) {
      setMensaje({ text: err.message, type: "error" });
    } finally {
      setCargando(false);
    }
  };

  let contenido;
  if (restableciendo && !token) {
    contenido = (
      <>
        <h1>Enlace no válido</h1>
        <p>El enlace para restablecer la contraseña está incompleto. Solicita uno nuevo.</p>
        <Link className="recuperar-boton" to="/recuperar">
          Solicitar enlace
        </Link>
      </>
    );
  } else if (restableciendo) {
    contenido = (
      <form onSubmit={guardarPassword}>
        <h1>Nueva contraseña</h1>
        <p>Escribe la nueva contraseña para tu cuenta.</p>
        <input
          type="password"
          placeholder="Nueva contraseña"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="new-password"
          minLength={6}
          required
          disabled={listo}
        />
        <input
          type="password"
          placeholder="Confirmar contraseña"
          value={confirmacion}
          onChange={(e) => setConfirmacion(e.target.value)}
          autoComplete="new-password"
          minLength={6}
          required
          disabled={listo}
        />
        <p className={`form-message ${mensaje.type}`}>{mensaje.text}</p>
        <button type="submit" disabled={cargando || listo}>
          {cargando ? "Guardando..." : "Guardar contraseña"}
        </button>
      </form>
    );
  } else {
    contenido = (
      <form onSubmit={solicitarEnlace}>
        <h1>¿Olvidaste tu contraseña?</h1>
        <p>Escribe el correo de tu cuenta y te enviaremos un enlace para crear una nueva.</p>
        <input
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          autoComplete="email"
          required
          disabled={listo}
        />
        <p className={`form-message ${mensaje.type}`}>{mensaje.text}</p>
        <button type="submit" disabled={cargando || listo}>
          {cargando ? "Enviando..." : "Enviar enlace"}
        </button>
      </form>
    );
  }

  return (
    <>
      <Header />
      <FontControls />

      <div className="recuperar-card">
        {contenido}
        <Link className="recuperar-volver" to="/">
          ← Volver a iniciar sesión
        </Link>
      </div>
    </>
  );
}
