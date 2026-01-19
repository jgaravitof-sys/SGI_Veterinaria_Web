from models.usuario import Usuario

class UsuarioManager:
    def __init__(self, db):
        self.db = db

    def agregar(self, usuario):
        self.db.ejecutar(
            "INSERT INTO usuarios (username, email, password_hash, rol, activo) VALUES (?,?,?,?,?)",
            (usuario.username, usuario.email, usuario.password_hash, usuario.rol, 1)
        )
        self.db.commit()

    def actualizar_usuario(self, usuario_id, username, email, rol, activo=None, password_hash=None):
        # Si no se pasa activo, conservar el valor actual
        if activo is None:
            cur = self.db.ejecutar("SELECT activo FROM usuarios WHERE id=?", (usuario_id,))
            activo = cur.fetchone()[0]

        if password_hash:
            self.db.ejecutar(
                "UPDATE usuarios SET username=?, email=?, rol=?, activo=?, password_hash=? WHERE id=?",
                (username, email, rol, activo, password_hash, usuario_id)
            )
        else:
            self.db.ejecutar(
                "UPDATE usuarios SET username=?, email=?, rol=?, activo=? WHERE id=?",
                    (username, email, rol, activo, usuario_id)
            )
        self.db.commit()

    def toggle(self, usuario_id):
        self.db.ejecutar(
            "UPDATE usuarios SET activo = CASE activo WHEN 1 THEN 0 ELSE 1 END WHERE id=?",
            (usuario_id,)
        )
        self.db.commit()

    def obtener_todos(self):
        cur = self.db.ejecutar(
            "SELECT id, username, email, password_hash, rol, fecha_creacion, activo FROM usuarios"
        )
        if cur is None:
            return []
        rows = cur.fetchall()
        usuarios = []
        for row in rows:
            u = Usuario(*row)
            u.activo = bool(row[6])  # tomar el valor de la DB
            usuarios.append(u)
        return usuarios
    
    def obtener_por_rol(self, rol: str):
        """
        Retorna todos los usuarios con el rol especificado.
        Ejemplo: 'veterinario', 'admin', 'cliente'
        """
        cur = self.db.ejecutar(
            "SELECT id, username FROM usuarios WHERE rol = ?", (rol,)
        )
        if cur is None:
            return []
        return cur.fetchall()

