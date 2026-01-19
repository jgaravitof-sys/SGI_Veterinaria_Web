from models.historial import HistorialClinico

class HistorialManager:
    def __init__(self, db):
        self.db = db

    def agregar(self, h: HistorialClinico) -> int:
        sql = """
            INSERT INTO historial
            (mascota_id, veterinario_id, motivo, diagnostico, tratamiento, observaciones, fecha_consulta)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        cur = self.db.ejecutar(sql, (
            h.mascota_id,
            h.veterinario_id,
            h.motivo.strip(),
            h.diagnostico.strip(),
            h.tratamiento.strip(),
            h.observaciones.strip(),
            h.fecha_consulta   # 👈 asegúrate que tu modelo HistorialClinico tenga este atributo
        ))
        ...


    def obtener(self, mascota_id: int):
        """
        Devuelve filas con la forma:
        (id, fecha_consulta, motivo, diagnostico, tratamiento, observaciones, veterinario)
        """
        cur = self.db.ejecutar(
            """SELECT h.id, h.fecha_consulta, h.motivo, h.diagnostico,
                    h.tratamiento, h.observaciones, u.username as veterinario
            FROM historial h
            JOIN usuarios u ON h.veterinario_id = u.id
            WHERE h.mascota_id=? ORDER BY h.fecha_consulta DESC""",
            (mascota_id,)
        )
        return cur.fetchall()


    def actualizar_por_id(self, registro_id: int, motivo: str,
                          diagnostico: str, tratamiento: str, observaciones: str) -> int:
        sql = """
            UPDATE historial
            SET motivo = ?, diagnostico = ?, tratamiento = ?, observaciones = ?
            WHERE id = ?
        """
        cur = self.db.ejecutar(sql, (motivo.strip(), diagnostico.strip(),
                                     tratamiento.strip(), observaciones.strip(),
                                     registro_id))
        try:
            if hasattr(self.db, "commit"):
                self.db.commit()
            elif hasattr(self.db, "conn") and hasattr(self.db.conn, "commit"):
                self.db.conn.commit()
        except Exception:
            pass
        try:
            return cur.rowcount
        except Exception:
            return 0

    def eliminar_por_id(self, registro_id: int) -> int:
        sql = "DELETE FROM historial WHERE id = ?"
        cur = self.db.ejecutar(sql, (registro_id,))
        try:
            if hasattr(self.db, "commit"):
                self.db.commit()
            elif hasattr(self.db, "conn") and hasattr(self.db.conn, "commit"):
                self.db.conn.commit()
        except Exception:
            pass
        try:
            return cur.rowcount
        except Exception:
            return 0
        
    def obtener_todas(self):
        """
        Devuelve todos los registros de historial con nombre de mascota y veterinario.
        """
        cur = self.db.ejecutar(
            """SELECT h.id,
                    m.nombre AS mascota,
                    u.username AS veterinario,
                    h.motivo,
                    h.diagnostico,
                    h.tratamiento,
                    h.fecha_consulta,
                    h.observaciones
            FROM historial h
            JOIN mascotas m ON h.mascota_id = m.id
            JOIN usuarios u ON h.veterinario_id = u.id
            ORDER BY h.fecha_consulta DESC"""
        )
        return cur.fetchall()
