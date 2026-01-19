class Usuario:
    def __init__(self, id, username, email, password_hash, rol, fecha_creacion, activo):
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.rol = rol   # 👈 ahora sí guarda el rol
        self.fecha_creacion = fecha_creacion
        self.activo = bool(activo)
