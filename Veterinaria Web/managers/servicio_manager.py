# managers/servicio_manager.py
from dataclasses import dataclass
from typing import Optional, List

@dataclass
class Servicio:
    id: Optional[int] = None
    nombre: str = ""
    categoria: str = ""
    precio: float = 0.0

class ServicioManager:
    def __init__(self, db):
        self.db = db

    def registrar(self, s: Servicio) -> int:
        cur = self.db.ejecutar(
            "INSERT INTO servicios (nombre, categoria, precio) VALUES (?, ?, ?)",
            (s.nombre, s.categoria, s.precio)
        )
        if hasattr(self.db, "commit"):
            self.db.commit()
        return cur.lastrowid

    def obtener_todos(self) -> List[Servicio]:
        rows = self.db.ejecutar("SELECT id, nombre, categoria, precio FROM servicios").fetchall()
        return [Servicio(*r) for r in rows]

    def actualizar(self, s: Servicio, servicio_id: int):
        self.db.ejecutar(
            "UPDATE servicios SET nombre=?, categoria=?, precio=? WHERE id=?",
            (s.nombre, s.categoria, s.precio, servicio_id)
        )
        if hasattr(self.db, "commit"):
            self.db.commit()
        return True

    def eliminar(self, servicio_id: int):
        self.db.ejecutar("DELETE FROM servicios WHERE id=?", (servicio_id,))
        if hasattr(self.db, "commit"):
            self.db.commit()
        return True
