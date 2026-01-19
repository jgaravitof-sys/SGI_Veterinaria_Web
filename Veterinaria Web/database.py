import sqlite3
from utils import hash_password

class DatabaseManager:
    def __init__(self, db_name="veterinaria.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()
        self.seed()

    def create_tables(self):
        c = self.conn.cursor()

        c.execute("""CREATE TABLE IF NOT EXISTS usuarios(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE,
            password_hash TEXT NOT NULL,
            rol TEXT NOT NULL DEFAULT 'recepcionista',
            activo INTEGER NOT NULL DEFAULT 1,
            fecha_creacion TEXT NOT NULL DEFAULT (datetime('now'))
        )""")

        c.execute("""UPDATE usuarios SET rol = LOWER(TRIM(rol));
        """)

        c.execute("""CREATE TABLE IF NOT EXISTS clientes(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            apellido TEXT NOT NULL,
            telefono TEXT,
            email TEXT,
            direccion TEXT,
            fecha_creacion TEXT NOT NULL DEFAULT (date('now'))
        )""")

        c.execute("""CREATE TABLE IF NOT EXISTS mascotas(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            especie TEXT NOT NULL,
            raza TEXT,
            color TEXT,
            tamano TEXT,
            anio_nacimiento INTEGER,
            observaciones TEXT,
            cliente_id INTEGER NOT NULL,
            FOREIGN KEY(cliente_id) REFERENCES clientes(id) ON DELETE CASCADE
        )""")

        # --- Verificar y añadir fecha_creacion en mascotas ---
        c.execute("PRAGMA table_info(mascotas);")
        cols = [r[1] for r in c.fetchall()]
        if "fecha_creacion" not in cols:
            c.execute("ALTER TABLE mascotas ADD COLUMN fecha_creacion TEXT;")
            c.execute("UPDATE mascotas SET fecha_creacion = datetime('now') WHERE fecha_creacion IS NULL;")

        c.execute("""CREATE TABLE IF NOT EXISTS historiales(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mascota_id INTEGER NOT NULL,
            veterinario_id INTEGER NOT NULL,
            fecha_consulta TEXT NOT NULL DEFAULT (datetime('now')),
            motivo TEXT,
            diagnostico TEXT,
            tratamiento TEXT,
            observaciones TEXT,
            FOREIGN KEY(mascota_id) REFERENCES mascotas(id) ON DELETE CASCADE,
            FOREIGN KEY(veterinario_id) REFERENCES usuarios(id)
        )""")

        c.execute("""CREATE TABLE IF NOT EXISTS servicios(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            categoria TEXT NOT NULL,
            precio REAL NOT NULL
        )""")

        c.execute("""CREATE TABLE IF NOT EXISTS facturas(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id INTEGER NOT NULL,
            mascota_id INTEGER NOT NULL,
            fecha TEXT NOT NULL DEFAULT (datetime('now')),
            total REAL NOT NULL DEFAULT 0,
            pagada INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY(cliente_id) REFERENCES clientes(id),
            FOREIGN KEY(mascota_id) REFERENCES mascotas(id)
        )""")

        c.execute("""CREATE TABLE IF NOT EXISTS factura_detalle(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            factura_id INTEGER NOT NULL,
            servicio_id INTEGER NOT NULL,
            precio REAL NOT NULL,
            FOREIGN KEY(factura_id) REFERENCES facturas(id) ON DELETE CASCADE,
            FOREIGN KEY(servicio_id) REFERENCES servicios(id)
        )""")

        c.execute("""CREATE TABLE IF NOT EXISTS recordatorios(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mascota_id INTEGER NOT NULL,
            tipo TEXT,
            fecha TEXT,
            enviado INTEGER NOT NULL DEFAULT 0,
            cliente_id INTEGER,
            correo TEXT,
            asunto TEXT,
            mensaje TEXT,
            adjuntos TEXT,
            FOREIGN KEY(mascota_id) REFERENCES mascotas(id) ON DELETE CASCADE,
            FOREIGN KEY(cliente_id) REFERENCES clientes(id) ON DELETE CASCADE
        )""")

        # --- Migración: eliminar índice único viejo si existe ---
        c.execute("PRAGMA index_list(recordatorios);")
        indices = [row[1] for row in c.fetchall()]
        if "ux_recordatorios_mascota_tipo_fecha" in indices:
            c.execute("DROP INDEX ux_recordatorios_mascota_tipo_fecha;")

        c.execute(
            "CREATE INDEX IF NOT EXISTS ix_recordatorios_mascota_tipo_fecha "
            "ON recordatorios(mascota_id, tipo, fecha);"
        )

        c.execute("""CREATE TABLE IF NOT EXISTS vacunas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mascota_id INTEGER NOT NULL,
            nombre TEXT NOT NULL,
            fecha_aplicacion DATE NOT NULL,
            proxima_fecha DATE,
            observaciones TEXT,
            FOREIGN KEY (mascota_id) REFERENCES mascotas(id)
        )""")

        c.execute("""CREATE TABLE IF NOT EXISTS pagos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            factura_id INTEGER NOT NULL,
            monto REAL NOT NULL CHECK(monto >= 0),
            metodo TEXT NOT NULL,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (factura_id) REFERENCES facturas(id)
        )""")

        # *** MIGRACIÓN DE TABLA AUDITORIA ***
        # Verificar si la tabla auditoria existe
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='auditoria'")
        tabla_existe = c.fetchone()
        
        if tabla_existe:
            # Verificar estructura actual
            c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='auditoria'")
            result = c.fetchone()
            table_sql = result[0] if result else ""
            
            # Verificar si tiene columna detalles
            c.execute("PRAGMA table_info(auditoria);")
            columns = [col[1] for col in c.fetchall()]
            has_detalles = 'detalles' in columns
            
            # Si necesita migración (CURRENT_TIMESTAMP o falta detalles)
            if 'CURRENT_TIMESTAMP' in table_sql or not has_detalles:
                print("Migrando tabla auditoria...")
                
                # Crear tabla temporal
                c.execute("""CREATE TABLE auditoria_temp (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario TEXT NOT NULL,
                    accion TEXT NOT NULL,
                    tabla TEXT NOT NULL,
                    registro_id INTEGER,
                    detalles TEXT,
                    fecha TIMESTAMP DEFAULT (datetime('now', 'localtime'))
                )""")
                
                # Copiar datos existentes
                if has_detalles:
                    c.execute("""INSERT INTO auditoria_temp (id, usuario, accion, tabla, registro_id, detalles, fecha)
                                 SELECT id, usuario, accion, tabla, registro_id, detalles, 
                                        datetime(fecha, 'localtime')
                                 FROM auditoria""")
                else:
                    c.execute("""INSERT INTO auditoria_temp (id, usuario, accion, tabla, registro_id, fecha)
                                 SELECT id, usuario, accion, tabla, registro_id, 
                                        datetime(fecha, 'localtime')
                                 FROM auditoria""")
                
                # Reemplazar tabla
                c.execute("DROP TABLE auditoria")
                c.execute("ALTER TABLE auditoria_temp RENAME TO auditoria")
                print("Tabla auditoria migrada correctamente.")
        else:
            # Crear tabla nueva directamente
            c.execute("""CREATE TABLE auditoria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT NOT NULL,
                accion TEXT NOT NULL,
                tabla TEXT NOT NULL,
                registro_id INTEGER,
                detalles TEXT,
                fecha TIMESTAMP DEFAULT (datetime('now', 'localtime'))
            )""")

        # --- Migración de facturas ---
        c.execute("PRAGMA table_info(facturas);")
        cols = [r[1] for r in c.fetchall()]
        if "total_pagado" not in cols:
            c.execute("ALTER TABLE facturas ADD COLUMN total_pagado REAL DEFAULT 0;")

        self.conn.commit()

    def seed(self):
        c = self.conn.cursor()
        # Admin por defecto
        c.execute("SELECT 1 FROM usuarios WHERE username='admin'")
        if not c.fetchone():
            c.execute("INSERT INTO usuarios(username,email,password_hash,rol) VALUES (?,?,?,?)",
                      ("admin", "admin@example.com", hash_password("admin123"), "admin"))

        # Servicios base
        c.execute("SELECT COUNT(*) FROM servicios")
        if c.fetchone()[0] == 0:
            base = [
                ("Consulta general", "Consulta", 40000.0),
                ("Vacunación", "Preventivo", 60000.0),
                ("Desparasitación", "Preventivo", 35000.0),
                ("Profilaxis dental", "Procedimiento", 120000.0),
                ("Radiografía", "Imagenología", 90000.0),
                ("Ecografía", "Imagenología", 110000.0),
            ]
            c.executemany("INSERT INTO servicios(nombre,categoria,precio) VALUES (?,?,?)", base)
        c.execute("UPDATE usuarios SET rol = LOWER(TRIM(rol))")
        self.conn.commit()

    def commit(self):
        self.conn.commit()

    def ejecutar(self, query, params=()):
        cur = self.conn.cursor()
        cur.execute(query, params)
        self.conn.commit()
        return cur

    def consultar(self, query, params=()):
        cur = self.conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

    def cerrar(self):
        self.conn.close()

    def clientes_todos(self):
        cur = self.conn.cursor()
        cur.execute("SELECT id, nombre, apellido, email FROM clientes ORDER BY nombre")
        return cur.fetchall()

    def mascotas_todos(self):
        cur = self.conn.cursor()
        cur.execute("""
            SELECT m.id, m.nombre, m.especie, m.raza,
                   c.nombre AS cliente_nombre, c.apellido AS cliente_apellido
            FROM mascotas m
            INNER JOIN clientes c ON m.cliente_id = c.id
            ORDER BY m.nombre
        """)
        return cur.fetchall()
    
    def mascotas_por_cliente(self, cliente_id):
        cur = self.conn.cursor()
        cur.execute("""
            SELECT m.id, m.nombre, m.especie, m.raza
            FROM mascotas m
            WHERE m.cliente_id = ?
            ORDER BY m.nombre
        """, (cliente_id,))
        return cur.fetchall()
    
    def execute_query(self, query, params=()):
        cur = self.conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
