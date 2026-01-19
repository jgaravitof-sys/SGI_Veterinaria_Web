import re
import hashlib
from typing import Optional

# Validaciones (solo letras, espacios, tildes y ñ)
PATRON_NOMBRE = r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$'
PATRON_EMAIL = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
PATRON_TELEFONO = r'^[0-9]{7,15}$'

def validar_nombre(valor: str) -> bool:
    return bool(re.fullmatch(PATRON_NOMBRE, (valor or "").strip()))

def validar_email(valor: Optional[str]) -> bool:
    if not valor:
        return True
    return bool(re.fullmatch(PATRON_EMAIL, valor.strip()))

def validar_telefono(valor: Optional[str]) -> bool:
    if not valor:
        return True
    return bool(re.fullmatch(PATRON_TELEFONO, valor.strip()))

def hash_password(pw: str) -> str:
    return hashlib.sha256((pw or "").encode()).hexdigest()

# ---- Stubs de notificación (listos para implementar de verdad) ----
def enviar_email(destino: str, asunto: str, cuerpo: str) -> bool:
    """Stub; aquí conectarías smtplib/SMTP o un servicio como SendGrid."""
    print(f"[EMAIL SIMULADO] -> {destino} | {asunto}\n{cuerpo}\n")
    return True

def enviar_sms(numero: str, mensaje: str) -> bool:
    """Stub; aquí conectarías Twilio/Nexmo/Sinch."""
    print(f"[SMS SIMULADO] -> {numero} | {mensaje}\n")
    return True