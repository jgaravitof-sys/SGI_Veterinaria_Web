from models.vacuna import Vacuna
from typing import List

class VacunaManager:
    def __init__(self, db):
        self.db = db

    def registrar(self, v: Vacuna) -> int:
        cur = self.db.ejecutar(
            "INSERT INTO vacunas (mascota_id, nombre, fecha_aplicacion, proxima_fecha, observaciones) VALUES (?,?,?,?,?)",
            (v.mascota_id, v.nombre.strip(), v.fecha_aplicacion, v.proxima_fecha, v.observaciones)
        )

        from managers.recordatorio_manager import RecordatorioManager
        RecordatorioManager(self.db).programar_recordatorio(v.mascota_id, f"Vacuna: {v.nombre}", v.proxima_fecha)
        return cur.lastrowid

    def listar_por_mascota(self, mascota_id: int) -> List[tuple]:
        return self.db.ejecutar(
            "SELECT id, nombre, fecha_aplicacion, proxima_fecha, observaciones FROM vacunas WHERE mascota_id=? ORDER BY fecha_aplicacion DESC",
            (mascota_id,)
        ).fetchall()
    
    def obtener_todas(self) -> List[Vacuna]:
        rows = self.db.ejecutar(
            "SELECT id, mascota_id, nombre, fecha_aplicacion, proxima_fecha, observaciones FROM vacunas"
        ).fetchall()
        return [Vacuna(*r) for r in rows]
    
    def eliminar(self, vacuna_id: int) -> bool:
        """Elimina una vacuna por su ID."""
        self.db.ejecutar("DELETE FROM vacunas WHERE id=?", (vacuna_id,))
        if hasattr(self.db, "commit"):
            self.db.commit()
        return True

