from dataclasses import dataclass
from typing import List  

@dataclass
class Factura:
    cliente_id: int
    mascota_id: int
    servicio_ids: List[int]   
