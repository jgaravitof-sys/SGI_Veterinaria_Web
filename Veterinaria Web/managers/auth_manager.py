from utils import hash_password
import hashlib

class AuthManager:
    def __init__(self, db):
        self.db = db
        self.session_user = None  # {"id":.., "username":.., "rol":..}

    def login(self, username, password):
        # Obtener usuario por username
        user = self.db.ejecutar(
        "SELECT id, username, email, password_hash, rol, activo, fecha_creacion FROM usuarios WHERE username=?",
        (username,)
        ).fetchone()

        if user:
            stored_hash = user[3]  # password_hash
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            if stored_hash == password_hash:
                return {
                    "id": user[0],
                    "username": user[1],
                    "email": user[2],
                    "rol": user[4],
                    "activo": user[5],
                    "fecha_creacion": user[6]  # <- agregado
                }

        return None

    def logout(self):
        self.session_user = None

    def is_authenticated(self) -> bool:
        return self.session_user is not None

    def has_permission(self, role: str) -> bool:
        if not self.is_authenticated():
            return False
        my = self.session_user["rol"]
        if role == "admin":
            return my == "admin"
        if role == "veterinario":
            return my in ("admin", "veterinario")
        return True