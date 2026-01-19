from dataclasses import dataclass
from typing import Optional

@dataclass
class Vacuna:
    id: Optional[int] = None
    mascota_id: int = 0
    nombre: str = ""
    fecha_aplicacion: str = "" # ´YYYY-MM-DD´
    proxima_fecha: Optional[str] = None
    observaciones: str = ""