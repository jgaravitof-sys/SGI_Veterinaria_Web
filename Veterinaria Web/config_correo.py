import smtplib
import sqlite3
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class CorreoManager:
    def __init__(self, db_name="veterinaria.db"):
        # Credenciales de correo (remitente fijo)
        self.remitente = "sgiveterinariaucentral@gmail.com"
        self.contrasena = "qkrm rkpj cyyw huyl"  # Contraseña de aplicación de Gmail

        # Configuración servidor SMTP (Gmail)
        self.servidor_smtp = "smtp.gmail.com"
        self.puerto_smtp = 587

        # Conexión a base de datos
        self.conn = sqlite3.connect(db_name)
        self.conn.row_factory = sqlite3.Row  # Permite acceder a columnas por nombre

        # Asunto y mensaje fijos (puedes cambiarlos en la interfaz si quieres)
        self.asunto = "Recordatorio de cita | SGI Veterinaria UCentral"
        self.mensaje = "Buenas, tiene unaokjshasjd"

    # ------------------------------
    # Métodos de base de datos
    # ------------------------------
    def obtener_clientes(self):
        """Devuelve todos los clientes con email registrado"""
        cur = self.conn.cursor()
        cur.execute("SELECT id, nombre, apellido, email FROM clientes WHERE email IS NOT NULL")
        return cur.fetchall()

    def obtener_cliente_por_id(self, cliente_id):
        """Devuelve un cliente por ID"""
        cur = self.conn.cursor()
        cur.execute("SELECT id, nombre, apellido, email FROM clientes WHERE id = ?", (cliente_id,))
        return cur.fetchone()

    # ------------------------------
    # Métodos de envío de correo
    # ------------------------------
    def enviar_correo(self, destinatario):
        """Envía un correo al destinatario recibido desde la BD"""
        try:
            msg = MIMEMultipart()
            msg["From"] = self.remitente
            msg["To"] = destinatario
            msg["Subject"] = self.asunto
            msg.attach(MIMEText(self.mensaje, "plain"))

            server = smtplib.SMTP(self.servidor_smtp, self.puerto_smtp)
            server.starttls()
            server.login(self.remitente, self.contrasena)
            server.sendmail(self.remitente, destinatario, msg.as_string())
            server.quit()

            print(f"✅ Correo enviado correctamente a {destinatario}")

        except Exception as e:
            print(f"❌ Error al enviar correo a {destinatario}: {e}")

    def enviar_a_cliente_por_id(self, cliente_id):
        """Envía un correo al cliente elegido (por ID desde Combobox)"""
        cliente = self.obtener_cliente_por_id(cliente_id)
        if cliente and cliente["email"]:
            self.enviar_correo(cliente["email"])
        else:
            print("⚠️ Cliente no encontrado o sin correo registrado.")

    def enviar_a_todos(self):
        """Envía un correo a todos los clientes"""
        clientes = self.obtener_clientes()
        for cliente in clientes:
            if cliente["email"]:
                self.enviar_correo(cliente["email"])

    def cerrar(self):
        """Cierra la conexión a la base de datos"""
        self.conn.close()