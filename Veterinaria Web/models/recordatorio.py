from dataclasses import dataclass

@dataclass
class Recordatorio:
    id: int | None = None
    cliente_id: int | None = None
    mascota_id: int | None = None
    correo: str | None = None
    asunto: str | None = None
    mensaje: str | None = None
    adjuntos: str | None = None
    tipo: str | None = None