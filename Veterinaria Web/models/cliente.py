from dataclasses import dataclass
from datetime import datetime

@dataclass
class Cliente:
    id: int           # obligatorio
    nombre: str
    apellido: str
    telefono: str
    email: str
    direccion: str
    fecha_creacion: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
