from dataclasses import dataclass
from datetime import datetime

@dataclass
class Mascota:
    id: int
    nombre: str
    especie: str
    raza: str
    color: str
    tamano: str
    anio_nacimiento: int
    observaciones: str
    cliente_id: int
    fecha_creacion: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
