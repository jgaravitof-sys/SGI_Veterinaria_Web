from dataclasses import dataclass
from typing import Optional

@dataclass
class Servicio:
    id: Optional[int] = None
    nombre: str = ""              
    categoria: str = ""           
    precio: float = 0.0       
