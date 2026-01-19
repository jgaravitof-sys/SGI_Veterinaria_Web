# managers/recordatorio_manager.py
from datetime import date, datetime
from config_correo import CorreoManager

class RecordatorioManager:
    """
    Manager para recordatorios:
    - Soporta crear recordatorios con: mascota_id, asunto, mensaje, adjuntos, fecha.
    - listar() devuelve una lista de tuplas (row, estado) donde row tiene:
      (id, cliente_label, mascota_label, asunto, mensaje, fecha, correo, adjuntos)
    - pendientes() devuelve recordatorios no enviados cuya fecha <= hoy.
    - enviar_pendientes_por_correo() usa CorreoManager (intenta aceptar adjuntos si el CorreoManager lo soporta).
    """

    def __init__(self, db):
        self.db = db

    # -------------------
    # Inserción / actualización
    # -------------------
    def registrar_recordatorio(self, recordatorio):
        fecha = getattr(recordatorio, "fecha", None) or date.today().isoformat()
        tipo = getattr(recordatorio, "tipo", None) or "General"  # valor por defecto si no viene

        query = """
            INSERT INTO recordatorios (cliente_id, mascota_id, correo, asunto, mensaje, adjuntos, tipo, fecha, enviado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
        """
        params = (
            recordatorio.cliente_id,
            recordatorio.mascota_id,
            recordatorio.correo,
            recordatorio.asunto,
            recordatorio.mensaje,
            recordatorio.adjuntos,
            tipo,
            fecha
        )
        self.db.ejecutar(query, params)

    def programar(self, mascota_id: int, tipo: str, fecha):
        """Compatibilidad: mantiene la inserción antigua por si tu tabla aún usa 'tipo'."""
        self.db.ejecutar(
            """INSERT INTO recordatorios(mascota_id,tipo,fecha) VALUES (?,?,?)""",
            (mascota_id, tipo.strip(), fecha)
        )

    def programar_recordatorio(self, mascota_id, tipo, fecha):
        """Compatibilidad: evita duplicados en la forma antigua."""
        exists = self.db.ejecutar(
            "SELECT 1 FROM recordatorios WHERE mascota_id=? AND tipo=? AND fecha=?",
            (mascota_id, tipo, fecha)
        ).fetchone()
        if exists:
            return False
        self.db.ejecutar("INSERT INTO recordatorios (mascota_id, tipo, fecha) VALUES (?,?,?)",
                        (mascota_id, tipo, fecha))
        return True

    def actualizar(self, recordatorio_id: int, mascota_id: int, tipo: str, fecha):
        """Compatibilidad: actualizar registro (firma antigua)."""
        query = """
        UPDATE recordatorios
        SET mascota_id = ?, tipo = ?, fecha = ?
        WHERE id = ?
        """
        self.db.ejecutar(query, (mascota_id, tipo.strip(), fecha, recordatorio_id))

    # -------------------
    # Listados
    # -------------------
    def listar(self):
        """
        Devuelve una lista de tuples (row, estado) donde row tiene columnas:
        (id, cliente_label, mascota_label, asunto, mensaje, fecha, correo, adjuntos)
        'estado' es uno de: 'vencido', 'hoy', 'proximo' calculado desde r.fecha.
        """
        query = """
        SELECT 
            r.id,
            c.id || ' - ' || c.nombre || ' ' || c.apellido AS cliente,
            m.id || ' - ' || m.nombre AS mascota,
            COALESCE(r.asunto, r.tipo) AS asunto,
            COALESCE(r.mensaje, '') AS mensaje,
            r.fecha,
            COALESCE(c.email, r.correo) AS correo,
            r.adjuntos
        FROM recordatorios r
        JOIN mascotas m ON r.mascota_id = m.id
        JOIN clientes c ON m.cliente_id = c.id
        ORDER BY r.fecha ASC
        """
        rows = self.db.consultar(query)  # espera lista de rows/tuplas
        resultado = []
        hoy = date.today()

        for row in rows:
            # row puede ser sqlite.Row o tupla; trabajamos por índices
            fecha_raw = row[5]
            estado = "proximo"
            try:
                # Aseguramos solo parte fecha YYYY-MM-DD si viene con tiempo
                fecha_str = str(fecha_raw)[:10]
                dt = datetime.strptime(fecha_str, "%Y-%m-%d").date()
                dif = (dt - hoy).days
                if dif < 0:
                    estado = "vencido"
                elif dif == 0:
                    estado = "hoy"
                else:
                    estado = "proximo"
            except Exception:
                estado = "proximo"

            resultado.append((row, estado))

        return resultado

    # -------------------
    # Eliminación
    # -------------------
    def eliminar(self, recordatorio_id):
        query = "DELETE FROM recordatorios WHERE id = ?"
        self.db.ejecutar(query, (recordatorio_id,))

    # -------------------
    # Pendientes / envío
    # -------------------
    def pendientes(self):
        """
        Devuelve filas pendientes (enviado=0) cuya fecha <= hoy.
        Forma de cada fila (tal como se selecciona): 
        (id, mascota_id, asunto, mensaje, fecha, nombre_mascota, email, telefono, adjuntos)
        """
        query = """
        SELECT r.id, r.mascota_id, COALESCE(r.asunto, r.tipo) AS asunto, COALESCE(r.mensaje, '') AS mensaje,
               r.fecha, m.nombre, c.email, c.telefono, r.adjuntos
        FROM recordatorios r
        JOIN mascotas m ON m.id = r.mascota_id
        JOIN clientes c ON c.id = m.cliente_id
        WHERE r.enviado=0 AND date(r.fecha) <= date('now')
        """
        cur = self.db.ejecutar(query)
        return cur.fetchall()

    def marcar_enviados(self, ids: list):
        if not ids:
            return
        qmarks = ",".join(["?"] * len(ids))
        self.db.ejecutar(f"UPDATE recordatorios SET enviado=1 WHERE id IN ({qmarks})", tuple(ids))

    def enviar_correo(self, destinatario, asunto=None, mensaje=None, adjuntos=None):
        """
        Envía un correo inmediato usando CorreoManager.
        - Primero intenta llamar a enviar_correo con firma (email, asunto, mensaje, adjuntos) si existe.
        - Si la firma no coincide, cae al comportamiento clásico: setear asunto/mensaje en CorreoManager y llamar enviar_correo(email).
        """
        correo_mgr = CorreoManager()
        try:
            # intento firme moderna: enviar_correo(email, asunto, mensaje, adjuntos)
            try:
                correo_mgr.enviar_correo(destinatario, asunto, mensaje, adjuntos)
                return True
            except TypeError:
                # fallback: setear atributos y llamar enviar_correo(email)
                if asunto:
                    correo_mgr.asunto = asunto
                if mensaje:
                    correo_mgr.mensaje = mensaje
                # si CorreoManager soporta adjuntos como atributo
                if adjuntos and hasattr(correo_mgr, "adjuntos"):
                    correo_mgr.adjuntos = adjuntos
                correo_mgr.enviar_correo(destinatario)
                return True
        except Exception as e:
            # loguea/propaga según prefieras; aquí imprimimos para diagnóstico
            print(f"Error al enviar correo a {destinatario}: {e}")
            return False
        finally:
            try:
                correo_mgr.cerrar()
            except Exception:
                pass

    def enviar_pendientes_por_correo(self):
        """
        Envía todos los pendientes y marca como enviados. Maneja adjuntos si están presentes (y si CorreoManager lo permite).
        """
        enviados = []
        for row in self.pendientes():
            # row: id, mascota_id, asunto, mensaje, fecha, nombre, email, telefono, adjuntos
            rid, mascota_id, asunto, mensaje, fecha, nombre, email, tel, adjuntos = row
            if not email:
                continue
            cuerpo = mensaje or f"Hola, recuerda {asunto} de {nombre} el {fecha}."
            # adjuntos en DB pueden venir como 'a.pdf;b.doc' -> convertir a lista o pasar tal cual según CorreoManager
            adj_list = adjuntos.split(";") if adjuntos else None

            ok = self.enviar_correo(email, asunto=asunto, mensaje=cuerpo, adjuntos=adj_list)
            if ok:
                enviados.append(rid)

        if enviados:
            self.marcar_enviados(enviados)

    def eliminar(self, recordatorio_id):
        query = "DELETE FROM recordatorios WHERE id = ?"
        self.db.ejecutar(query, (recordatorio_id,))