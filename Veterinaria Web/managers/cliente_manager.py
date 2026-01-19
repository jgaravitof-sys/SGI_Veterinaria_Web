# managers/cliente_manager.py
from models.cliente import Cliente

class ClienteManager:
    def __init__(self, db):
        self.db = db  # 🔹 aquí recibimos el DatabaseManager
        # No necesitamos crear tablas, DatabaseManager ya lo hace

    def registrar_cliente(self, cliente):
        """
        cliente: objeto Cliente con atributos nombre, apellido, telefono, email, direccion
        Retorna id insertado (int) o lanza excepción.
        """
        cur = self.db.ejecutar(
            "INSERT INTO clientes (nombre, apellido, telefono, email, direccion, fecha_creacion) VALUES (?,?,?,?,?, date('now'))",
            (cliente.nombre, cliente.apellido, cliente.telefono, cliente.email, cliente.direccion)
        )
        try:
            return cur.lastrowid
        except Exception:
            # fallback si tu wrapper no devuelve cursor con lastrowid
            res = self.db.ejecutar("SELECT last_insert_rowid()").fetchone()
            return res[0] if res else None

    def buscar_cliente(self, criterio):
        """Buscar cliente por ID, nombre o apellido"""
        cur = self.db.ejecutar(
            """
            SELECT * FROM clientes 
            WHERE id=? OR nombre LIKE ? OR apellido LIKE ?
            """,
            (criterio, f"%{criterio}%", f"%{criterio}%")
        )
        return cur.fetchall()

    def obtener_todos(self):
        cur = self.db.ejecutar("SELECT * FROM clientes")
        filas = cur.fetchall()
        return [Cliente(f[0], f[1], f[2], f[3], f[4], f[5], f[6]) for f in filas]  # f[0]=id

    def eliminar_cliente(self, cliente_id: int):
        """Eliminar cliente por ID"""
        self.db.ejecutar("DELETE FROM clientes WHERE id=?", (cliente_id,))
        self.db.commit()  # 🔹 Agregar commit
        return True

    def actualizar_cliente(self, cliente: Cliente, cliente_id: int):
        """Actualizar datos de un cliente existente"""
        self.db.ejecutar(
            """
            UPDATE clientes
            SET nombre=?, apellido=?, telefono=?, email=?, direccion=?
            WHERE id=?
            """,
            (cliente.nombre, cliente.apellido, cliente.telefono, cliente.email, cliente.direccion, cliente_id)
        )
        self.db.commit()  # 🔹 Agregar commit
        return True