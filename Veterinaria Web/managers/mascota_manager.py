# managers/mascota_manager.py
from models.mascota import Mascota

class MascotaManager:
    def __init__(self, db_manager):
        self.db_manager = db_manager

    def registrar_mascota(self, mascota: Mascota):
        """
        Inserta una nueva mascota en la base de datos.
        """
        cur = self.db_manager.ejecutar(
            """
            INSERT INTO mascotas (nombre, especie, raza, color, tamano, anio_nacimiento, observaciones, cliente_id, fecha_creacion) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            (mascota.nombre, mascota.especie, mascota.raza, mascota.color,
             mascota.tamano, mascota.anio_nacimiento, mascota.observaciones, mascota.cliente_id)
        )
        try:
            return cur.lastrowid
        except Exception:
            res = self.db_manager.ejecutar("SELECT last_insert_rowid()").fetchone()
            return res[0] if res else None

    def obtener_todas(self):
        """
        Devuelve todas las mascotas registradas como objetos Mascota.
        """
        cur = self.db_manager.ejecutar("SELECT * FROM mascotas")
        filas = cur.fetchall()
        return [
            Mascota(
                id=f[0],
                nombre=f[1],
                especie=f[2],
                raza=f[3],
                color=f[4],
                tamano=f[5],
                anio_nacimiento=f[6],
                observaciones=f[7],
                cliente_id=f[8],
                fecha_creacion=f[9] if len(f) > 9 else None
            )
            for f in filas
        ]

    def buscar_por_cliente(self, cliente_id: int):
        """
        Devuelve todas las mascotas de un cliente específico.
        """
        cur = self.db_manager.ejecutar("SELECT * FROM mascotas WHERE cliente_id=?", (cliente_id,))
        filas = cur.fetchall()
        return [
            Mascota(
                id=f[0],
                nombre=f[1],
                especie=f[2],
                raza=f[3],
                color=f[4],
                tamano=f[5],
                anio_nacimiento=f[6],
                observaciones=f[7],
                cliente_id=f[8],
                fecha_creacion=f[9] if len(f) > 9 else None
            )
            for f in filas
        ]

    def actualizar_mascota(self, mascota_id, nombre, especie, raza, color, tamano, anio_nacimiento, observaciones, cliente_id):
        """
        Actualiza los datos de una mascota.
        """
        query = """
            UPDATE mascotas
            SET nombre = ?, especie = ?, raza = ?, color = ?, tamano = ?, 
                anio_nacimiento = ?, observaciones = ?, cliente_id = ?
            WHERE id = ?
            """
        self.db_manager.ejecutar(query, (nombre, especie, raza, color, tamano, anio_nacimiento, observaciones, cliente_id, mascota_id))

    def eliminar(self, mascota_id: int):
        """
        Elimina una mascota por su ID.
        """
        self.db_manager.ejecutar("DELETE FROM mascotas WHERE id=?", (mascota_id,))
        self.db_manager.commit()
        return True