from dataclasses import dataclass

@dataclass
class HistorialClinico:
    mascota_id: int
    veterinario_id: int
    motivo: str
    diagnostico: str
    tratamiento: str
    observaciones: str = ""