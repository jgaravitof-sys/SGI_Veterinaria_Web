from datetime import datetime

class AuditoriaManager:
    def __init__(self, db):
        self.db = db

    def registrar(self, usuario, accion, tabla, registro_id=None, detalles=None):
        """
        Registra una acción en la auditoría
        - usuario: nombre del usuario que ejecuta la acción
        - accion: descripción de la acción (ej: "Crear Cliente", "Editar Mascota")
        - tabla: nombre de la tabla afectada
        - registro_id: ID del registro afectado (si aplica)
        - detalles: información adicional sobre la operación
        """

        fecha_actual = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        sql = """
            INSERT INTO auditoria (usuario, accion, tabla, registro_id, detalles)
            VALUES (?, ?, ?, ?, ?)
        """
        self.db.ejecutar(sql, (usuario, accion, tabla, registro_id, detalles))
        self.db.commit()

    def obtener_todos(self):
        cur = self.db.ejecutar("""
            SELECT id, usuario, accion, tabla, registro_id, detalles, fecha 
            FROM auditoria 
            ORDER BY fecha DESC
        """)
        return cur.fetchall()