import os
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError
from sqlalchemy.orm import Session

from core.database import get_db
from core.mail import ErrorEnvioCorreo, correo_configurado, enviar_correo_recuperacion
from core.security import (
    RESET_EXPIRE_MINUTES,
    create_access_token,
    create_reset_token,
    decode_token,
    hash_password,
    reset_token_valido,
    verify_password,
)
from core.oauth import verificar_google, verificar_facebook
from models.usuario import Usuario
from schemas.oauth import GoogleLoginRequest, FacebookLoginRequest
from schemas.recuperacion import RecuperarPasswordRequest, RestablecerPasswordRequest
from services.usuario_service import obtener_o_crear_por_oauth

router = APIRouter(prefix="/auth", tags=["Autenticación"])


def _token_para(usuario: Usuario) -> dict:
    token = create_access_token({"sub": usuario.email, "rol": usuario.rol})
    return {"access_token": token, "token_type": "bearer"}


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    usuario = db.query(Usuario).filter(Usuario.email == form.username).first()
    if not usuario or not verify_password(form.password, usuario.password):
        raise HTTPException(status_code=401, detail="Credenciales inválidas.")

    return _token_para(usuario)


@router.post("/google")
def login_con_google(data: GoogleLoginRequest, db: Session = Depends(get_db)):
    """
    Inicio de sesión con Google. El frontend (Google Identity Services)
    entrega un "ID token" firmado por Google; aquí se verifica su firma y
    se busca o crea la cuenta correspondiente.
    """
    identidad = verificar_google(data.credential)
    usuario = obtener_o_crear_por_oauth(db, identidad)
    return _token_para(usuario)


@router.post("/facebook")
def login_con_facebook(data: FacebookLoginRequest, db: Session = Depends(get_db)):
    """
    Inicio de sesión con Facebook. El frontend (Facebook SDK) entrega un
    access token; aquí se verifica contra la Graph API de Facebook antes de
    confiar en los datos del perfil.
    """
    identidad = verificar_facebook(data.access_token)
    usuario = obtener_o_crear_por_oauth(db, identidad)
    return _token_para(usuario)


def _url_frontend() -> str:
    url = os.getenv("FRONTEND_URL") or os.getenv("ALLOWED_ORIGINS", "").split(",")[0]
    return (url.strip() or "http://localhost:5173").rstrip("/")


@router.post("/recuperar", status_code=status.HTTP_204_NO_CONTENT)
def recuperar_password(data: RecuperarPasswordRequest, db: Session = Depends(get_db)):
    """
    Envía un enlace para restablecer la contraseña. Responde igual exista o no
    la cuenta, para no revelar qué correos están registrados.
    """
    if not correo_configurado():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="La recuperación de contraseña no está disponible: falta configurar el correo en el servidor.",
        )

    usuario = db.query(Usuario).filter(Usuario.email == data.email).first()
    if not usuario:
        return

    token = create_reset_token(usuario.email, usuario.password)
    enlace = f"{_url_frontend()}/restablecer?token={quote(token)}"
    try:
        enviar_correo_recuperacion(usuario.email, usuario.nombre, enlace, RESET_EXPIRE_MINUTES)
    except ErrorEnvioCorreo as err:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="No se pudo enviar el correo de recuperación. Intenta más tarde.",
        ) from err


@router.post("/restablecer", status_code=status.HTTP_204_NO_CONTENT)
def restablecer_password(data: RestablecerPasswordRequest, db: Session = Depends(get_db)):
    error = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="El enlace no es válido o ya venció. Solicita uno nuevo.",
    )
    try:
        payload = decode_token(data.token)
    except JWTError:
        raise error

    usuario = db.query(Usuario).filter(Usuario.email == payload.get("sub")).first()
    if not usuario or not reset_token_valido(payload, usuario.password):
        raise error

    usuario.password = hash_password(data.password)
    db.commit()
