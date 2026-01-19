import random
import time
import os
import io
import traceback

from flask import Flask, render_template, request, redirect, send_file, url_for, session, flash, jsonify, make_response
from database import DatabaseManager
import sqlite3
from utils import hash_password
from datetime import datetime
from xhtml2pdf import pisa

# Managers
from managers.auth_manager import AuthManager
from managers.cliente_manager import ClienteManager
from managers.mascota_manager import MascotaManager
from managers.facturacion_manager import FacturacionManager
from managers.historial_manager import HistorialManager
from managers.recordatorio_manager import RecordatorioManager
from managers.usuario_manager import UsuarioManager
from managers.servicio_manager import ServicioManager
from managers.auditoria_manager import AuditoriaManager

# Models
from models.cliente import Cliente
from models.mascota import Mascota
from models.factura import Factura
from models.historial import HistorialClinico
from models.recordatorio import Recordatorio
from models.usuario import Usuario
from models.servicio import Servicio

app = Flask(__name__)
app.secret_key = "clave_secreta"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))  
db_path = os.path.join(BASE_DIR, "veterinaria.db")     
db = DatabaseManager(db_path)

# Instancias de managers
auth = AuthManager(db)
cliente_manager = ClienteManager(db)
mascota_manager = MascotaManager(db)
facturacion_manager = FacturacionManager(db)
historial_manager = HistorialManager(db)
recordatorio_manager = RecordatorioManager(db)
usuario_manager = UsuarioManager(db)
servicio_manager = ServicioManager(db)
auditoria_manager = AuditoriaManager(db)

# -----------------------------
# CONFIGURACIÓN DE ROLES CORREGIDA
# -----------------------------
# Mapeo de roles - Normaliza diferentes variantes al rol canónico
ROLE_ALIASES = {
    "administrador": "admin", "admin": "admin", "administrator": "admin",
    "medico": "medico", "médico": "medico", "veterinario": "veterinario", "doctor": "medico",
    "recepcionista": "recepcionista", "recep": "recepcionista", "reception": "recepcionista", "recepción": "recepcionista",
    "cliente": "cliente", "user": "cliente", "client": "cliente"
}

# Permisos por rol canónico
PERMISOS = {
    "admin": ["clientes", "mascotas", "facturas", "historial", "recordatorios", "servicios", "usuarios", "auditoria"],
    "medico": ["mascotas", "historial", "recordatorios"],
    "recepcionista": ["clientes", "mascotas", "facturas", "recordatorios", "servicios", "recepción"],  # Agregué servicios
    "cliente": ["mascotas", "recordatorios", "facturas"]
}

def normalizar_rol(rol_raw):
    """
    Normaliza un rol a su versión canónica.
    Ejemplo: 'Recepcionista' -> 'recepcionista'
    """
    if not rol_raw:
        return ""
    rol_norm = rol_raw.strip().lower()
    return ROLE_ALIASES.get(rol_norm, rol_norm)

def verificar_acceso(modulo: str) -> bool:
    rol_raw = session.get("rol", "")
    rol_canon = rol_raw.strip().lower()  # Simplificar la normalización
    
    # Mapear roles específicos
    if rol_canon in ['recepción', 'recepcionista']:
        rol_canon = 'recepcionista'
    elif rol_canon in ['admin', 'administrador']:
        rol_canon = 'admin'
    elif rol_canon in ['medico', 'médico', 'veterinario']:
        rol_canon = 'medico'
        
    tiene_permiso = modulo in PERMISOS.get(rol_canon, [])
    
    print(f"DEBUG: Rol raw='{rol_raw}', Canónico='{rol_canon}', Módulo='{modulo}', Permiso={tiene_permiso}")
    
    return tiene_permiso

def check_access_or_redirect(modulo: str):
    """
    Verifica acceso y redirige si no tiene permisos.
    Usar al inicio de cada ruta protegida.
    """
    if "user" not in session:
        return redirect(url_for("index"))
    if not verificar_acceso(modulo):
        flash(f"Acceso denegado para tu rol ({session.get('rol', 'Sin rol')}) al módulo {modulo}", "error")
        return redirect(url_for("index"))
    return None

# -----------------------------
# LOGIN CORREGIDO
# -----------------------------
@app.route("/")
def index():
    if "user" in session:
        return render_template("index.html")

    # Inicializar intentos si no existe
    if "attempts" not in session:
        session["attempts"] = 0

    # Mostrar captcha solo si ya falló al menos 1 vez
    a = b = None
    if session["attempts"] > 0:
        a = random.randint(1, 9)
        b = random.randint(1, 9)
        session["captcha_answer"] = a + b

    return render_template("login.html", a=a, b=b, attempts=session["attempts"])

@app.route("/login", methods=["POST"])
def login():
    username = request.form["username"]
    password = request.form["password"]
    captcha = request.form.get("captcha")

    # Inicializar intentos
    if "attempts" not in session:
        session["attempts"] = 0

    # Verificar si está bloqueado por tiempo
    if session.get("attempts", 0) >= 3:
        bloqueado_hasta = session.get("bloqueado_hasta")
        ahora = int(time.time())

        if not bloqueado_hasta:
            # Primera vez que pasa el límite → bloquear 60s
            session["bloqueado_hasta"] = ahora + 60
            flash("Demasiados intentos fallidos. Intenta de nuevo en 1 minuto.", "error")
            return redirect(url_for("index"))

        if ahora < bloqueado_hasta:
            faltan = bloqueado_hasta - ahora
            flash(f"⏳ Espera {faltan} segundos antes de volver a intentar.", "error")
            return redirect(url_for("index"))

        # Si ya pasó el tiempo, reiniciamos
        session["attempts"] = 0
        session.pop("bloqueado_hasta", None)

    # Si ya falló antes, verificar captcha
    if session["attempts"] > 0:
        if not captcha or int(captcha) != session.get("captcha_answer", -1):
            flash("Captcha incorrecto. Intenta de nuevo.", "error")
            session["attempts"] += 1
            auditoria_manager.registrar(username, "Login Fallido - Captcha", "usuarios", None, f"Captcha incorrecto para usuario: {username}")
            return redirect(url_for("index"))

    # Verificar credenciales
    user = auth.login(username, password)
    if user:
        session["user"] = user["username"]
        # CORRECCIÓN: Guardar rol original Y normalizado
        session["rol_original"] = user.get("rol", "")              
        session["rol"] = user.get("rol", "").lower()
        
        session.pop("attempts", None)
        session.pop("captcha_answer", None)
        session.pop("bloqueado_hasta", None)
        
        auditoria_manager.registrar(session["user"], "Login Exitoso", "usuarios", user.get("id"), f"Ingresó al sistema como {user['rol']}")
        flash(f"Bienvenido {username}, rol: {user['rol']}", "success")
        return redirect(url_for("index"))
    else:
        session["attempts"] += 1
        auditoria_manager.registrar(username, "Login Fallido - Credenciales", "usuarios", None, f"Credenciales incorrectas para: {username}")
        flash("Credenciales incorrectas.", "error")
        return redirect(url_for("index"))

@app.route("/logout")
def logout():
    usuario_actual = session.get("user", "Desconocido")
    auditoria_manager.registrar(usuario_actual, "Logout", "usuarios", None, f"Salió del sistema")
    session.clear()
    return redirect(url_for("index"))

# -----------------------------
# HELPERS (compatibilidad mínima)
# -----------------------------
def _clientes_todos():
    """Devuelve lista de clientes usando el método disponible en ClienteManager."""
    if hasattr(cliente_manager, "obtener_todos"):
        return cliente_manager.obtener_todos()
    if hasattr(cliente_manager, "obtener_todas"):
        return cliente_manager.obtener_todas()
    if hasattr(cliente_manager, "listar"):
        return cliente_manager.listar()
    return []

def _mascotas_todos():
    if hasattr(mascota_manager, "obtener_todos"):
        return mascota_manager.obtener_todos()
    if hasattr(mascota_manager, "obtener_todas"):
        return mascota_manager.obtener_todas()
    if hasattr(mascota_manager, "listar"):
        return mascota_manager.listar()
    return []

# -----------------------------
# CLIENTES
# -----------------------------
@app.route("/clientes")
def clientes():
    res = check_access_or_redirect("clientes")
    if res: return res

    clientes = _clientes_todos()
    return render_template("clientes.html", clientes=clientes)

@app.route("/clientes/nuevo", methods=["GET", "POST"])
def nuevo_cliente():
    res = check_access_or_redirect("clientes")
    if res: return res

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        apellido = request.form.get("apellido", "").strip()
        telefono = request.form.get("telefono", "").strip()
        email = request.form.get("email", "").strip()
        direccion = request.form.get("direccion", "").strip()

        cliente = Cliente(0, nombre, apellido, telefono, email, direccion)

        resultado = None
        if hasattr(cliente_manager, "registrar"):
            resultado = cliente_manager.registrar(cliente)
        elif hasattr(cliente_manager, "registrar_cliente"):
            resultado = cliente_manager.registrar_cliente(cliente)
        else:
            raise RuntimeError("ClienteManager no tiene método de registro compatible.")
        
        auditoria_manager.registrar(session["user"], "Crear Cliente", "clientes", resultado, f"Creó cliente: {nombre} {apellido}")
        return redirect(url_for("clientes"))
    
    return render_template("clientes.html")

@app.route("/clientes/eliminar/<int:cliente_id>", methods=["POST"])
def eliminar_cliente(cliente_id):
    res = check_access_or_redirect("clientes")
    if res: return res

    cliente_obj = None
    nombre_cliente = f"ID: {cliente_id}"
    
    # Intentar obtener el nombre del cliente antes de eliminar
    if hasattr(cliente_manager, "obtener_por_id"):
        cliente_obj = cliente_manager.obtener_por_id(cliente_id)
    elif hasattr(cliente_manager, "buscar"):
        cliente_obj = cliente_manager.buscar(cliente_id)
    elif hasattr(cliente_manager, "buscar_cliente"):
        cliente_obj = cliente_manager.buscar_cliente(cliente_id)
    elif hasattr(cliente_manager, "obtener"):
        cliente_obj = cliente_manager.obtener(cliente_id)
        
    if cliente_obj:
        if hasattr(cliente_obj, "nombre"):
            nombre_cliente = f"{cliente_obj.nombre} {cliente_obj.apellido}"
        elif isinstance(cliente_obj, (list, tuple)) and len(cliente_obj) >= 2:
            nombre_cliente = f"{cliente_obj[1]} {cliente_obj[2]}"

    if hasattr(cliente_manager, "eliminar"):
        cliente_manager.eliminar(cliente_id)
    elif hasattr(cliente_manager, "eliminar_cliente"):
        cliente_manager.eliminar_cliente(cliente_id)
    else:
        raise RuntimeError("ClienteManager no tiene método eliminar compatible.")
    
    auditoria_manager.registrar(session["user"], "Eliminar Cliente", "clientes", cliente_id, f"Eliminó cliente: {nombre_cliente}")
    return redirect(url_for("clientes"))

@app.route("/clientes/editar/<int:cliente_id>", methods=["GET", "POST"])
def editar_cliente(cliente_id):
    res = check_access_or_redirect("clientes")
    if res: return res

    # Obtener cliente por id (intenta varios nombres)
    cliente_obj = None
    if hasattr(cliente_manager, "obtener_por_id"):
        cliente_obj = cliente_manager.obtener_por_id(cliente_id)
    elif hasattr(cliente_manager, "buscar"):
        cliente_obj = cliente_manager.buscar(cliente_id)
    elif hasattr(cliente_manager, "buscar_cliente"):
        cliente_obj = cliente_manager.buscar_cliente(cliente_id)
    elif hasattr(cliente_manager, "obtener"):
        cliente_obj = cliente_manager.obtener(cliente_id)

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        apellido = request.form.get("apellido", "").strip()
        telefono = request.form.get("telefono", "").strip()
        email = request.form.get("email", "").strip()
        direccion = request.form.get("direccion", "").strip()

        cliente = Cliente(cliente_id, nombre, apellido, telefono, email, direccion)

        if hasattr(cliente_manager, "actualizar"):
            try:
                cliente_manager.actualizar(cliente_id, cliente)
            except TypeError:
                cliente_manager.actualizar(cliente)
        elif hasattr(cliente_manager, "actualizar_cliente"):
            cliente_manager.actualizar_cliente(cliente, cliente_id)
        else:
            raise RuntimeError("ClienteManager no tiene método actualizar compatible.")

        auditoria_manager.registrar(session["user"], "Editar Cliente", "clientes", cliente_id, f"Editó cliente: {nombre} {apellido}")
        flash("Cliente actualizado correctamente", "success")
        return redirect(url_for("clientes"))

    if cliente_obj:
        return render_template("editar_cliente.html", cliente=cliente_obj)
    return redirect(url_for("clientes"))

# -----------------------------
# MASCOTAS
# -----------------------------
@app.route("/mascotas")
def mascotas():
    res = check_access_or_redirect("mascotas")
    if res: return res

    mascotas = _mascotas_todos()
    clientes = _clientes_todos()
    return render_template("mascotas.html", mascotas=mascotas, clientes=clientes)

@app.route("/mascotas/nueva", methods=["POST"])
def nueva_mascota():
    res = check_access_or_redirect("mascotas")
    if res: return res

    nombre = request.form.get("nombre", "").strip()
    especie = request.form.get("especie", "").strip()
    raza = request.form.get("raza", "").strip()
    color = request.form.get("color", "").strip()
    tamano = request.form.get("tamano", "").strip()
    anio_nacimiento = request.form.get("anio_nacimiento") or None
    observaciones = request.form.get("observaciones", "").strip()
    cliente_id = request.form.get("cliente_id")

    cliente_id = int(cliente_id) if cliente_id else None

    mascota = Mascota(0, nombre, especie, raza, color, tamano, anio_nacimiento, observaciones, cliente_id)

    resultado = None
    if hasattr(mascota_manager, "registrar"):
        resultado = mascota_manager.registrar(mascota)
    elif hasattr(mascota_manager, "registrar_mascota"):
        resultado = mascota_manager.registrar_mascota(mascota)
    else:
        raise RuntimeError("MascotaManager no tiene método registrar compatible.")

    auditoria_manager.registrar(session["user"], "Crear Mascota", "mascotas", resultado, f"Registró mascota: {nombre} ({especie})")
    return redirect(url_for("mascotas"))

@app.route("/mascotas/editar/<int:mascota_id>", methods=["POST"])
def editar_mascota(mascota_id):
    res = check_access_or_redirect("mascotas")
    if res: return res

    nombre = request.form.get("nombre", "").strip()
    especie = request.form.get("especie", "").strip()
    raza = request.form.get("raza", "").strip()
    color = request.form.get("color", "").strip()
    tamano = request.form.get("tamano", "").strip()
    anio_nacimiento = request.form.get("anio_nacimiento") or None
    observaciones = request.form.get("observaciones", "").strip()
    cliente_id = request.form.get("cliente_id")
    cliente_id = int(cliente_id) if cliente_id else None

    if hasattr(mascota_manager, "actualizar"):
        mascota_manager.actualizar(mascota_id, nombre, especie, raza, color, tamano, anio_nacimiento, observaciones, cliente_id)
    elif hasattr(mascota_manager, "actualizar_mascota"):
        mascota_manager.actualizar_mascota(mascota_id, nombre, especie, raza, color, tamano, anio_nacimiento, observaciones, cliente_id)
    else:
        raise RuntimeError("MascotaManager no tiene método actualizar compatible.")

    auditoria_manager.registrar(session["user"], "Editar Mascota", "mascotas", mascota_id, f"Editó mascota: {nombre} ({especie})")
    return redirect(url_for("mascotas"))

@app.route("/mascotas/eliminar/<int:mascota_id>", methods=["POST"])
def eliminar_mascota(mascota_id):
    res = check_access_or_redirect("mascotas")
    if res: return res

    nombre_mascota = f"ID: {mascota_id}"
    
    # Intentar obtener el nombre antes de eliminar
    if hasattr(mascota_manager, "obtener_por_id"):
        mascota_obj = mascota_manager.obtener_por_id(mascota_id)
        if mascota_obj and hasattr(mascota_obj, "nombre"):
            nombre_mascota = f"{mascota_obj.nombre} ({mascota_obj.especie})"
    
    if hasattr(mascota_manager, "eliminar"):
        mascota_manager.eliminar(mascota_id)
    elif hasattr(mascota_manager, "eliminar_mascota"):
        mascota_manager.eliminar_mascota(mascota_id)
    else:
        raise RuntimeError("MascotaManager no tiene método eliminar compatible.")
    
    auditoria_manager.registrar(session["user"], "Eliminar Mascota", "mascotas", mascota_id, f"Eliminó mascota: {nombre_mascota}")
    return redirect(url_for("mascotas"))

@app.route("/facturas")
def facturas():
    if "user" not in session:
        return redirect(url_for("index"))
    
    try:
        # Obtener datos reales de la BD
        facturas = facturacion_manager.obtener_facturas()
        clientes = facturacion_manager.listar_clientes()
        servicios = servicio_manager.obtener_todos()
        metricas = facturacion_manager.obtener_metricas_dia()
        
    except Exception as e:
        print(f"Error cargando datos: {e}")
        facturas = []
        clientes = []
        servicios = []
        metricas = {'facturas_hoy': 0, 'total_dia': 0.0, 'promedio': 0.0, 'total_servicios': 0}
    
    return render_template("facturas.html", 
                         facturas=facturas, 
                         clientes=clientes,
                         servicios=servicios,
                         metricas=metricas)

@app.route("/facturas/nueva", methods=["GET", "POST"])
def nueva_factura():
    if "user" not in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        try:
            # Obtener datos del formulario
            cliente_id = request.form.get("cliente_id")
            mascota_id = request.form.get("mascota_id")
            servicio_ids = request.form.getlist("servicio_ids")

            print(f"DEBUG - Datos recibidos:")
            print(f"  Cliente ID: {cliente_id}")
            print(f"  Mascota ID: {mascota_id}")
            print(f"  Servicio IDs: {servicio_ids}")

            # Validaciones básicas
            if not cliente_id:
                flash("Debe seleccionar un cliente", "error")
                return redirect(url_for("facturas"))

            if not mascota_id:
                flash("Debe seleccionar una mascota", "error")
                return redirect(url_for("facturas"))

            if not servicio_ids:
                flash("Debe seleccionar al menos un servicio", "error")
                return redirect(url_for("facturas"))

            # Convertir a enteros
            cliente_id = int(cliente_id)
            mascota_id = int(mascota_id)
            servicio_ids = [int(sid) for sid in servicio_ids if sid]

            # Crear factura
            factura_id = facturacion_manager.crear_factura(cliente_id, mascota_id, servicio_ids)
            
            flash(f"Factura #{factura_id} creada exitosamente", "success")
            return redirect(url_for("facturas"))

        except ValueError as e:
            flash(f"Error de validación: {str(e)}", "error")
            print(f"ERROR ValueError: {e}")
            return redirect(url_for("facturas"))
        
        except Exception as e:
            flash(f"Error inesperado: {str(e)}", "error")
            print(f"ERROR Exception: {e}")
            return redirect(url_for("facturas"))

    # GET - mostrar formulario (mantiene tu lógica actual)
    try:
        clientes = facturacion_manager.listar_clientes()
        servicios = servicio_manager.obtener_todos()
        facturas = facturacion_manager.obtener_facturas()
        metricas = facturacion_manager.obtener_metricas_dia()
        
        return render_template("facturas.html", 
                             clientes=clientes, 
                             servicios=servicios, 
                             facturas=facturas,
                             metricas=metricas)
    except Exception as e:
        flash(f"Error cargando datos: {str(e)}", "error")
        print(f"ERROR cargando datos: {e}")
        return render_template("facturas.html", 
                             clientes=[], 
                             servicios=[], 
                             facturas=[],
                             metricas={'facturas_hoy': 0, 'total_dia': 0.0, 'promedio': 0.0, 'total_servicios': 0})

@app.route("/facturas/detalle/<int:factura_id>")
def detalle_factura(factura_id):
    if "user" not in session:
        return redirect(url_for("index"))
    
    try:
        # Usar el mismo método que funciona para PDF
        factura_raw = facturacion_manager.obtener_factura_completa(factura_id)
        
        if not factura_raw:
            return jsonify({'error': 'Factura no encontrada'}), 404
        
        # Procesar los datos igual que en el PDF
        factura = dict(factura_raw) if hasattr(factura_raw, 'keys') else {}
        
        # Mapear campos para que coincidan con el JavaScript del modal
        if 'cliente' in factura:
            factura['cliente_nombre'] = factura['cliente']
        if 'mascota' in factura:
            factura['mascota_nombre'] = factura['mascota']
        if 'especie' in factura:
            factura['mascota_especie'] = factura['especie']
        
        # Si tienes servicios como lista vacía, convertir a string
        if 'servicios' in factura and isinstance(factura['servicios'], list):
            if len(factura['servicios']) > 0:
                # Si hay servicios detallados, mantenerlos
                factura['servicios_detalle'] = factura['servicios']
                factura['servicios'] = ', '.join([s.get('nombre', 'Servicio') if isinstance(s, dict) else str(s) for s in factura['servicios']])
            else:
                # Si la lista está vacía, usar un servicio por defecto
                factura['servicios'] = 'Consulta General'
                factura['servicios_detalle'] = []
        
        # Asegurar campos esenciales
        factura.setdefault('cliente_nombre', 'N/A')
        factura.setdefault('mascota_nombre', 'N/A') 
        factura.setdefault('mascota_especie', 'N/A')
        factura.setdefault('servicios', 'Consulta General')
        
        print(f"Detalle factura {factura_id}: {factura}")
        
        return jsonify(factura)
        
    except Exception as e:
        print(f"Error obteniendo detalle factura {factura_id}: {str(e)}")
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

@app.route("/facturas/pdf/<int:factura_id>")
def generar_pdf_factura(factura_id):
    if "user" not in session:
        return redirect(url_for("index"))
    
    try:
        print(f"Generando PDF para factura {factura_id}")
        
        # Obtener datos completos de la factura
        factura_raw = facturacion_manager.obtener_factura_completa(factura_id)

        if not factura_raw:
            flash("Factura no encontrada", "error")
            return redirect(url_for("facturas"))
        
        # CORRECCIÓN: Procesar datos según el tipo devuelto por obtener_factura_completa
        factura = {}
        
        # Si es un diccionario (como indica tu FacturacionManager)
        if isinstance(factura_raw, dict):
            factura = factura_raw.copy()
        # Si es sqlite3.Row
        elif hasattr(factura_raw, 'keys'):
            factura = dict(factura_raw)
        # Si es tupla/lista
        elif isinstance(factura_raw, (list, tuple)):
            # Mapear según el orden que devuelve tu query
            factura = {
                'id': factura_raw[0],
                'fecha': factura_raw[1],  
                'total': factura_raw[2],
                'estado': factura_raw[3],
                'cliente_nombre': factura_raw[5] if len(factura_raw) > 5 else 'N/A',
                'mascota_nombre': factura_raw[9] if len(factura_raw) > 9 else 'N/A',
                'especie': factura_raw[10] if len(factura_raw) > 10 else 'N/A'
            }
        
        # Mapear campos según tu FacturacionManager
        if 'cliente' in factura and 'cliente_nombre' not in factura:
            factura['cliente_nombre'] = factura['cliente']
        if 'mascota' in factura and 'mascota_nombre' not in factura:
            factura['mascota_nombre'] = factura['mascota']
        
        # Asegurar campos esenciales
        factura.setdefault('id', factura_id)
        factura.setdefault('fecha', datetime.now().strftime('%Y-%m-%d'))
        factura.setdefault('cliente_nombre', 'N/A')
        factura.setdefault('mascota_nombre', 'N/A')
        factura.setdefault('estado', 'pendiente')
        factura.setdefault('total', 0)
        
        # Procesar servicios si existen
        if 'servicios' in factura:
            if isinstance(factura['servicios'], list):
                # Si es lista de objetos servicio
                servicios_nombres = []
                for s in factura['servicios']:
                    if isinstance(s, dict):
                        servicios_nombres.append(s.get('nombre', 'Servicio'))
                    elif hasattr(s, 'nombre'):
                        servicios_nombres.append(s.nombre)
                    else:
                        servicios_nombres.append(str(s))
                factura['servicios'] = ', '.join(servicios_nombres)
            # Si ya es string, mantenerlo
        else:
            factura['servicios'] = 'Consulta General'

        print(f"Datos procesados para PDF: {factura}")
                
        # Renderizar el template HTML para PDF
        html = render_template("factura_pdf.html", factura=factura)
        
        # Crear el PDF en memoria
        result = io.BytesIO()
        pdf_status = pisa.CreatePDF(io.StringIO(html), dest=result)
        
        if pdf_status.err:
            print(f"Error en pisa: {pdf_status.err}")
            raise Exception(f"Error generando PDF: {pdf_status.err}")
        
        # Crear la respuesta HTTP con el PDF
        response = make_response(result.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=factura_{factura_id}.pdf'
        
        print(f"PDF generado exitosamente para factura {factura_id}")
        return response
        
    except Exception as e:
        print(f"Error completo generando PDF: {str(e)}")
        print(f"Tipo de error: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        flash(f"Error al generar PDF: {str(e)}", "error")
        return redirect(url_for("facturas"))

@app.route("/facturas/eliminar/<int:factura_id>", methods=["POST"])
def eliminar_factura(factura_id):
    facturacion_manager.eliminar(factura_id)
    return redirect(url_for("facturas"))

@app.route("/test/pdf/<int:factura_id>")
def test_pdf_simple(factura_id):
    """Test usando exactamente la misma lógica del ejemplo simple"""
    if "user" not in session:
        return redirect(url_for("index"))
    
    try:
        print(f"=== TEST PDF SIMPLE para factura {factura_id} ===")
        
        # Obtener datos
        factura = facturacion_manager.obtener_factura_completa(factura_id)
        if not factura:
            return f"<h1>Error: Factura {factura_id} no encontrada</h1>"
        
        # Usar template simple como el ejemplo
        html = render_template("test_factura.html", factura=factura)
        
        # Exactamente igual al ejemplo que funciona
        result = io.BytesIO()
        pisa.CreatePDF(io.StringIO(html), dest=result)

        response = make_response(result.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'inline; filename=test_factura_{factura_id}.pdf'
        
        return response
        
    except Exception as e:
        return f"""
        <h1>Error en Test PDF Simple</h1>
        <p>Error: {str(e)}</p>
        <p>Tipo: {type(e).__name__}</p>
        """

@app.route("/test/pdf/<int:factura_id>")
def test_pdf(factura_id):
    """Ruta de prueba para generar PDF"""
    if "user" not in session:
        return redirect(url_for("index"))
    
    try:
        # Verificar que la factura existe
        factura = facturacion_manager.obtener_factura_completa(factura_id)
        if not factura:
            return f"ERROR: Factura {factura_id} no encontrada"
        
        # Renderizar HTML
        html = render_template("factura_pdf.html", factura=factura)
        
        return f"""
        <h1>Test PDF - Vista previa HTML</h1>
        <p><strong>Factura ID:</strong> {factura_id}</p>
        <hr>
        <div style="border: 1px solid #ccc; padding: 20px;">
            {html}
        </div>
        <hr>
        <a href="/facturas/pdf/{factura_id}" class="btn btn-primary">Descargar PDF Real</a>
        """
        
    except Exception as e:
        return f"""
        <h1>Error en Test PDF</h1>
        <p><strong>Error:</strong> {str(e)}</p>
        <p><strong>Tipo:</strong> {type(e).__name__}</p>
        """

# Agregar esta ruta temporal en tu app.py para debug
@app.route("/debug/factura/<int:factura_id>")
def debug_factura_datos(factura_id):
    """Ver exactamente qué datos devuelve obtener_factura_completa"""
    try:
        # Obtener datos como lo hace la función PDF
        factura_raw = facturacion_manager.obtener_factura_completa(factura_id)
        
        html = f"""
        <h1>Debug Datos Factura {factura_id}</h1>
        
        <h2>Datos Raw:</h2>
        <p><strong>Tipo:</strong> {type(factura_raw)}</p>
        <p><strong>Contenido:</strong></p>
        <pre>{factura_raw}</pre>
        
        <h2>Si es dict-like:</h2>
        """
        
        if hasattr(factura_raw, 'keys'):
            html += "<p>Es dict-like. Claves disponibles:</p><ul>"
            for key in factura_raw.keys():
                html += f"<li><strong>{key}:</strong> {factura_raw[key]}</li>"
            html += "</ul>"
        
        if hasattr(factura_raw, '__dict__'):
            html += "<h2>Si es objeto con atributos:</h2><ul>"
            for attr, value in factura_raw.__dict__.items():
                html += f"<li><strong>{attr}:</strong> {value}</li>"
            html += "</ul>"
            
        if isinstance(factura_raw, (list, tuple)):
            html += f"<h2>Es lista/tupla con {len(factura_raw)} elementos:</h2><ul>"
            for i, item in enumerate(factura_raw):
                html += f"<li><strong>Índice {i}:</strong> {item} (tipo: {type(item)})</li>"
            html += "</ul>"
        
        # También probar métodos alternativos del manager
        html += "<h2>Otros métodos disponibles en FacturacionManager:</h2><ul>"
        metodos = [m for m in dir(facturacion_manager) if not m.startswith('_') and 'factura' in m.lower()]
        for metodo in metodos:
            html += f"<li>{metodo}</li>"
        html += "</ul>"
        
        return html
        
    except Exception as e:
        return f"<h1>Error</h1><p>{e}</p><pre>{traceback.format_exc()}</pre>"

# También agregar esta función para probar diferentes métodos
@app.route("/debug/factura/metodos/<int:factura_id>")
def debug_metodos_factura(factura_id):
    """Probar diferentes métodos para obtener datos completos"""
    html = f"<h1>Probando métodos para Factura {factura_id}</h1>"
    
    # Método 1: obtener_factura_completa (actual)
    try:
        if hasattr(facturacion_manager, 'obtener_factura_completa'):
            datos1 = facturacion_manager.obtener_factura_completa(factura_id)
            html += f"<h2>obtener_factura_completa:</h2><pre>{datos1}</pre>"
    except Exception as e:
        html += f"<h2>obtener_factura_completa - ERROR:</h2><p>{e}</p>"
    
    # Método 2: Buscar factura básica + datos relacionados
    try:
        if hasattr(facturacion_manager, 'obtener_facturas'):
            facturas = facturacion_manager.obtener_facturas()
            factura_encontrada = None
            for f in facturas:
                if (hasattr(f, 'id') and f.id == factura_id) or (isinstance(f, (list, tuple)) and f[0] == factura_id):
                    factura_encontrada = f
                    break
            html += f"<h2>Desde obtener_facturas:</h2><pre>{factura_encontrada}</pre>"
    except Exception as e:
        html += f"<h2>obtener_facturas - ERROR:</h2><p>{e}</p>"
    
    # Método 3: Consulta directa a la base de datos
    try:
        # Consulta SQL directa para obtener todos los datos
        query = """
        SELECT 
            f.id as factura_id,
            f.fecha,
            f.total,
            f.estado,
            c.nombre || ' ' || c.apellido as cliente_nombre,
            c.email as cliente_email,
            c.telefono as cliente_telefono,
            m.nombre as mascota_nombre,
            m.especie as mascota_especie,
            m.raza as mascota_raza,
            GROUP_CONCAT(s.nombre) as servicios
        FROM facturas f
        LEFT JOIN clientes c ON f.cliente_id = c.id
        LEFT JOIN mascotas m ON f.mascota_id = m.id
        LEFT JOIN factura_servicios fs ON f.id = fs.factura_id
        LEFT JOIN servicios s ON fs.servicio_id = s.id
        WHERE f.id = ?
        GROUP BY f.id
        """
        
        resultado = db.execute_query(query, (factura_id,))
        html += f"<h2>Consulta SQL directa:</h2><pre>{resultado}</pre>"
        
    except Exception as e:
        html += f"<h2>Consulta SQL - ERROR:</h2><p>{e}</p>"
    
    return html

@app.route("/debug/pdf/<int:factura_id>")
def debug_pdf(factura_id):
    """Diagnóstico completo paso a paso"""
    output = []
    
    try:
        output.append(f"<h1>DEBUG PDF - Factura {factura_id}</h1>")
        
        # Paso 1: Verificar sesión
        if "user" not in session:
            output.append("<p style='color:red'>❌ ERROR: Usuario no logueado</p>")
            return "<br>".join(output)
        output.append("<p style='color:green'>✅ Usuario logueado correctamente</p>")
        
        # Paso 2: Verificar imports
        try:
            import io
            from xhtml2pdf import pisa
            output.append("<p style='color:green'>✅ Imports correctos (io, pisa)</p>")
        except Exception as e:
            output.append(f"<p style='color:red'>❌ ERROR en imports: {e}</p>")
            return "<br>".join(output)
        
        # Paso 3: Verificar manager
        try:
            if hasattr(facturacion_manager, 'obtener_factura_completa'):
                output.append("<p style='color:green'>✅ Manager tiene método obtener_factura_completa</p>")
            else:
                output.append("<p style='color:orange'>⚠️ Manager NO tiene método obtener_factura_completa</p>")
                output.append("<p>Métodos disponibles en facturacion_manager:</p>")
                metodos = [m for m in dir(facturacion_manager) if not m.startswith('_')]
                output.append(f"<ul>{''.join([f'<li>{m}</li>' for m in metodos[:10]])}</ul>")
        except Exception as e:
            output.append(f"<p style='color:red'>❌ ERROR con manager: {e}</p>")
        
        # Paso 4: Intentar obtener datos (versión fallback)
        try:
            # Intentar con método original
            if hasattr(facturacion_manager, 'obtener_factura_completa'):
                factura = facturacion_manager.obtener_factura_completa(factura_id)
            else:
                # Fallback: datos de prueba
                factura = {
                    'id': factura_id,
                    'cliente_nombre': 'Cliente Test',
                    'mascota_nombre': 'Mascota Test',
                    'fecha': '2024-01-01',
                    'servicios': 'Consulta General',
                    'total': 50000,
                    'estado': 'pendiente'
                }
                output.append("<p style='color:orange'>⚠️ Usando datos de prueba</p>")
            
            if factura:
                output.append("<p style='color:green'>✅ Datos de factura obtenidos</p>")
                output.append(f"<pre>{factura}</pre>")
            else:
                output.append("<p style='color:red'>❌ Factura no encontrada</p>")
                return "<br>".join(output)
                
        except Exception as e:
            output.append(f"<p style='color:red'>❌ ERROR obteniendo factura: {e}</p>")
            return "<br>".join(output)
        
        # Paso 5: Verificar template
        try:
            # Crear HTML mínimo
            html_minimo = f"""
            <!DOCTYPE html>
            <html>
            <head><meta charset="UTF-8"><title>Test</title></head>
            <body>
                <h1>Test Factura #{factura.get('id', 'N/A')}</h1>
                <p>Cliente: {factura.get('cliente_nombre', 'N/A')}</p>
                <p>Total: ${factura.get('total', 0)}</p>
            </body>
            </html>
            """
            
            output.append("<p style='color:green'>✅ HTML mínimo creado</p>")
            output.append(f"<details><summary>Ver HTML</summary><pre>{html_minimo[:500]}...</pre></details>")
            
        except Exception as e:
            output.append(f"<p style='color:red'>❌ ERROR creando HTML: {e}</p>")
            return "<br>".join(output)
        
        # Paso 6: Intentar crear PDF
        try:
            result = io.BytesIO()
            pdf_status = pisa.CreatePDF(io.StringIO(html_minimo), dest=result)
            
            output.append(f"<p>PDF Status - Error: {pdf_status.err}</p>")
            output.append(f"<p>PDF Bytes generados: {len(result.getvalue())}</p>")
            
            if pdf_status.err:
                output.append(f"<p style='color:red'>❌ Error en pisa: {pdf_status.err}</p>")
                if hasattr(pdf_status, 'log') and pdf_status.log:
                    output.append(f"<p>Log: {pdf_status.log}</p>")
            else:
                output.append("<p style='color:green'>✅ PDF generado correctamente</p>")
                output.append(f"<p><a href='/test/pdf/simple/{factura_id}' target='_blank'>Descargar PDF Test</a></p>")
            
        except Exception as e:
            output.append(f"<p style='color:red'>❌ ERROR creando PDF: {e}</p>")
            import traceback
            output.append(f"<pre>{traceback.format_exc()}</pre>")
        
        return "<br>".join(output)
        
    except Exception as e:
        return f"<h1>ERROR GENERAL</h1><p>{e}</p><pre>{traceback.format_exc()}</pre>"

@app.route("/test/pdf/simple/<int:factura_id>")
def test_pdf_minimo(factura_id):
    """Versión mínima para generar PDF"""
    try:
        # Datos mínimos
        factura = {
            'id': factura_id,
            'cliente_nombre': 'Cliente Test',
            'mascota_nombre': 'Mascota Test',
            'total': 50000
        }
        
        # HTML súper simple
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Test Factura</title>
        </head>
        <body>
            <h1>Factura #{factura['id']}</h1>
            <p>Cliente: {factura['cliente_nombre']}</p>
            <p>Mascota: {factura['mascota_nombre']}</p>
            <p>Total: ${factura['total']}</p>
        </body>
        </html>
        """
        
        # Generar PDF exactamente como el ejemplo
        result = io.BytesIO()
        pisa.CreatePDF(io.StringIO(html), dest=result)

        response = make_response(result.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'inline; filename=test_{factura_id}.pdf'
        
        return response
        
    except Exception as e:
        return f"<h1>ERROR</h1><p>{str(e)}</p>"

@app.route("/test/html/<int:factura_id>")  
def test_html(factura_id):
    """Ver el HTML que se generaría para PDF"""
    try:
        # Obtener datos reales si es posible
        if hasattr(facturacion_manager, 'obtener_factura_completa'):
            factura = facturacion_manager.obtener_factura_completa(factura_id)
        else:
            factura = {
                'id': factura_id,
                'cliente_nombre': 'Cliente Test',
                'mascota_nombre': 'Mascota Test', 
                'fecha': '2024-01-01',
                'servicios': 'Consulta General',
                'total': 50000,
                'estado': 'pendiente'
            }
        
        # Renderizar template si existe
        try:
            html = render_template("factura_pdf.html", factura=factura)
        except:
            # Si no existe el template, crear HTML simple
            html = f"""
            <!DOCTYPE html>
            <html>
            <head><meta charset="UTF-8"><title>Factura</title></head>
            <body>
                <h1>Factura #{factura.get('id', 'N/A')}</h1>
                <p><b>Cliente:</b> {factura.get('cliente_nombre', 'N/A')}</p>
                <p><b>Mascota:</b> {factura.get('mascota_nombre', 'N/A')}</p>
                <p><b>Servicios:</b> {factura.get('servicios', 'N/A')}</p>
                <p><b>Total:</b> ${factura.get('total', 0)}</p>
            </body>
            </html>
            """
        
        return html
        
    except Exception as e:
        return f"<h1>ERROR</h1><p>{str(e)}</p>"

# -----------------------------
# HISTORIAL
# -----------------------------
@app.route("/historial")
def historial():
    res = check_access_or_redirect("historial")
    if res: return res

    # Usar conexión directa a la base de datos
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    query = """
    SELECT 
        h.id,
        m.nombre,
        v.username,
        h.motivo,
        h.diagnostico,
        h.tratamiento,
        h.observaciones,
        h.fecha_consulta,
        h.mascota_id,
        h.veterinario_id
    FROM historial h
    JOIN mascotas m ON h.mascota_id = m.id
    JOIN usuarios v ON h.veterinario_id = v.id
    ORDER BY h.fecha_consulta DESC
    """

    cursor.execute(query)
    historiales = cursor.fetchall()
    conn.close()

    mascotas = mascota_manager.obtener_todas()
    veterinarios = usuario_manager.obtener_por_rol(normalizar_rol("veterinario"))

    return render_template(
        "historial.html",
        historiales=historiales,
        mascotas=mascotas,
        veterinarios=veterinarios
    )

@app.route("/historial/nuevo", methods=["POST"])
def nuevo_historial():
    res = check_access_or_redirect("historial")
    if res: return res

    mascota_id = request.form["mascota_id"]
    veterinario_id = request.form["veterinario_id"]
    motivo = request.form["motivo"]
    diagnostico = request.form["diagnostico"]
    tratamiento = request.form["tratamiento"]
    observaciones = request.form["observaciones"]

    registro = HistorialClinico(
        mascota_id=mascota_id,
        veterinario_id=veterinario_id,
        motivo=motivo,
        diagnostico=diagnostico,
        tratamiento=tratamiento,
        observaciones=observaciones
    )
    resultado = historial_manager.agregar(registro)
    auditoria_manager.registrar(session["user"], "Crear Historial", "historial_clinico", resultado, f"Registró historial para mascota ID: {mascota_id}")
    return redirect(url_for("historial"))

@app.route("/historial/editar/<int:historial_id>", methods=["POST"])
def editar_historial(historial_id):
    res = check_access_or_redirect("historial")
    if res: return res

    motivo = request.form["motivo"]
    diagnostico = request.form["diagnostico"]
    tratamiento = request.form["tratamiento"]
    observaciones = request.form["observaciones"]

    historial_manager.actualizar_por_id(historial_id, motivo, diagnostico, tratamiento, observaciones)
    auditoria_manager.registrar(session["user"], "Editar Historial", "historial_clinico", historial_id, f"Editó historial ID: {historial_id}")
    return redirect(url_for("historial"))

@app.route("/historial/eliminar/<int:historial_id>", methods=["POST"])
def eliminar_historial(historial_id):
    res = check_access_or_redirect("historial")
    if res: return res

    historial_manager.eliminar_por_id(historial_id)
    auditoria_manager.registrar(session["user"], "Eliminar Historial", "historial_clinico", historial_id, f"Eliminó historial ID: {historial_id}")
    return redirect(url_for("historial"))

# -----------------------------
# RECORDATORIOS
# -----------------------------
@app.route("/recordatorios")
def recordatorios():
    res = check_access_or_redirect("recordatorios")
    if res: return res

    clientes = db.clientes_todos()
    mascotas = db.mascotas_todos()
    recordatorios = recordatorio_manager.listar()
    return render_template("recordatorios.html", recordatorios=recordatorios, clientes=clientes, mascotas=mascotas)

@app.route("/recordatorios/eliminar/<int:recordatorio_id>")
def eliminar_recordatorio(recordatorio_id):
    res = check_access_or_redirect("recordatorios")
    if res: return res

    recordatorio_manager.eliminar(recordatorio_id)
    auditoria_manager.registrar(session["user"], "Eliminar Recordatorio", "recordatorios", recordatorio_id, f"Eliminó recordatorio ID: {recordatorio_id}")
    flash("Recordatorio eliminado correctamente", "success")
    return redirect(url_for("recordatorios"))

@app.route("/mascotas/<int:cliente_id>")
def mascotas_por_cliente(cliente_id):
    res = check_access_or_redirect("mascotas")
    if res: return res

    mascotas = mascota_manager.buscar_por_cliente(cliente_id)
    resultado = [
        {
            "id": m.id,
            "nombre": m.nombre,
            "especie": m.especie,
            "raza": m.raza,
            "color": m.color,
            "tamano": m.tamano,
            "anio_nacimiento": m.anio_nacimiento,
            "observaciones": m.observaciones
        }
        for m in mascotas
    ]
    return jsonify(resultado)

def _cliente_por_id(cliente_id):
    """Devuelve un cliente por ID (id, nombre, correo)."""
    if hasattr(cliente_manager, "obtener_por_id"):
        return cliente_manager.obtener_por_id(cliente_id)
    elif hasattr(cliente_manager, "buscar"):
        return cliente_manager.buscar(cliente_id)
    elif hasattr(cliente_manager, "buscar_cliente"):
        return cliente_manager.buscar_cliente(cliente_id)
    elif hasattr(cliente_manager, "obtener"):
        return cliente_manager.obtener(cliente_id)
    return None

@app.route("/cliente/<int:cliente_id>")
def datos_cliente(cliente_id):
    res = check_access_or_redirect("clientes")
    if res: return res

    cliente = _cliente_por_id(cliente_id)
    if cliente:
        if hasattr(cliente, "id"):
            return jsonify({
                "id": cliente.id,
                "nombre": f"{cliente.nombre} {cliente.apellido}",
                "correo": cliente.email
            })
        elif isinstance(cliente, (list, tuple)) and len(cliente) >= 3:
            return jsonify({"id": cliente[0], "nombre": cliente[1], "correo": cliente[2]})
    return jsonify({})

@app.route("/recordatorios/nuevo", methods=["GET", "POST"])
@app.route("/nuevo_recordatorio", methods=["GET", "POST"])
def nuevo_recordatorio():
    res = check_access_or_redirect("recordatorios")
    if res: return res

    if request.method == "POST":
        cliente_id = request.form.get("cliente_id")
        mascota_id = request.form.get("mascota_id")
        correo = request.form.get("correo")
        asunto = request.form.get("asunto")
        mensaje = request.form.get("mensaje")

        if not cliente_id or not mascota_id or not correo:
            flash("Debes seleccionar cliente, mascota y correo.", "error")
            return redirect(url_for("recordatorios"))

        recordatorio = Recordatorio(
            cliente_id=cliente_id,
            mascota_id=mascota_id,
            correo=correo,
            asunto=asunto,
            mensaje=mensaje,
            adjuntos=None,
            tipo="correo"
        )
        resultado = recordatorio_manager.registrar_recordatorio(recordatorio)
        auditoria_manager.registrar(session["user"], "Crear Recordatorio", "recordatorios", resultado, f"Creó recordatorio para {correo}")

        if hasattr(recordatorio_manager, "enviar_correo"):
            recordatorio_manager.enviar_correo(correo, asunto, mensaje, None)

        flash("✅ Recordatorio creado y enviado.", "success")
        return redirect(url_for("recordatorios"))

    clientes = _clientes_todos()
    return render_template("nuevo_recordatorio.html", clientes=clientes)

@app.route("/recordatorios/enviar", methods=["POST"])
def enviar_recordatorios():
    res = check_access_or_redirect("recordatorios")
    if res: return res

    recordatorio_manager.enviar_pendientes_por_correo()
    auditoria_manager.registrar(session["user"], "Enviar Recordatorios", "recordatorios", None, "Envió recordatorios pendientes por correo")
    flash("Se enviaron los recordatorios pendientes por correo.", "success")
    return redirect(url_for("recordatorios"))

@app.route("/recordatorios/enviar/<int:recordatorio_id>", methods=["POST"])
def enviar_recordatorio_individual(recordatorio_id):
    res = check_access_or_redirect("recordatorios")
    if res: return res

    pendientes = recordatorio_manager.pendientes()
    for rid, mascota_id, tipo, fecha, nombre, email, tel in pendientes:
        if rid == recordatorio_id and email:
            mensaje = f"Hola, recuerda {tipo} de {nombre} el {fecha}."
            if hasattr(recordatorio_manager, "enviar_correo"):
                recordatorio_manager.enviar_correo(email, mensaje)
            elif hasattr(recordatorio_manager, "enviar"):
                recordatorio_manager.enviar(email, mensaje)
            if hasattr(recordatorio_manager, "marcar_enviados"):
                recordatorio_manager.marcar_enviados([rid])
            break

    flash("Correo enviado.", "success")
    return redirect(url_for("recordatorios"))

# -----------------------------
# SERVICIOS
# -----------------------------
@app.route("/servicios")
def servicios():
    q = request.args.get("q", "").strip()
    order_by = request.args.get("order_by", "id")
    order_dir = request.args.get("order_dir", "asc")

    if q:
        query = f"""
            SELECT id, nombre, categoria, precio
            FROM servicios
            WHERE nombre LIKE ? OR categoria LIKE ?
            ORDER BY {order_by} {order_dir}
        """
        servicios = db.consultar(query, (f"%{q}%", f"%{q}%"))
    else:
        query = f"SELECT id, nombre, categoria, precio FROM servicios ORDER BY {order_by} {order_dir}"
        servicios = db.consultar(query)

    return render_template("servicios.html", servicios=servicios, q=q,
                           order_by=order_by, order_dir=order_dir)

@app.route("/servicios/nuevo", methods=["POST"])
def nuevo_servicio():
    res = check_access_or_redirect("servicios")
    if res: return res

    nombre = request.form["nombre"]
    categoria = request.form["categoria"]
    precio = float(request.form["precio"])

    servicio = Servicio(nombre=nombre, categoria=categoria, precio=precio)
    resultado = servicio_manager.registrar(servicio)
    auditoria_manager.registrar(session["user"], "Crear Servicio", "servicios", resultado, f"Creó servicio: {nombre} (${precio})")
    return redirect(url_for("servicios"))

@app.route("/servicios/editar/<int:servicio_id>", methods=["POST"])
def editar_servicio(servicio_id):
    res = check_access_or_redirect("servicios")
    if res: return res

    nombre = request.form["nombre"]
    categoria = request.form["categoria"]
    precio = float(request.form["precio"])

    servicio = Servicio(id=servicio_id, nombre=nombre, categoria=categoria, precio=precio)
    servicio_manager.actualizar(servicio, servicio_id)
    auditoria_manager.registrar(session["user"], "Editar Servicio", "servicios", servicio_id, f"Editó servicio: {nombre} (${precio})")
    return redirect(url_for("servicios"))

@app.route("/servicios/eliminar/<int:servicio_id>", methods=["POST"])
def eliminar_servicio(servicio_id):
    res = check_access_or_redirect("servicios")
    if res: return res

    servicio_manager.eliminar(servicio_id)
    auditoria_manager.registrar(session["user"], "Eliminar Servicio", "servicios", servicio_id, f"Eliminó servicio ID: {servicio_id}")
    return redirect(url_for("servicios"))

# -----------------------------
# USUARIOS
# -----------------------------
@app.route("/usuarios")
def usuarios():
    res = check_access_or_redirect("usuarios")
    if res: return res

    usuarios = usuario_manager.obtener_todos()
    return render_template("usuarios.html", usuarios=usuarios)

@app.route("/usuarios/agregar", methods=["POST"])
def agregar_usuario():
    res = check_access_or_redirect("usuarios")
    if res: return res

    username = request.form["username"]
    email = request.form["email"]
    password = request.form["password"]
    rol = request.form["rol"]

    password_hash = hash_password(password)
    resultado = usuario_manager.agregar(Usuario(None, username, email, password_hash, rol))
    auditoria_manager.registrar(session["user"], "Crear Usuario", "usuarios", resultado, f"Creó usuario: {username} (Rol: {rol})")
    return redirect(url_for("usuarios"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        rol = "Cliente"

        password_hash = hash_password(password)
        resultado = usuario_manager.agregar(Usuario(None, username, email, password_hash, rol))
        auditoria_manager.registrar("Sistema", "Registro Usuario", "usuarios", resultado, f"Nuevo registro: {username}")

        flash("Usuario registrado correctamente. Ya puedes iniciar sesión.", "success")
        return redirect(url_for("index"))

    return render_template("register.html")

@app.route("/usuarios/editar/<int:usuario_id>", methods=["POST"])
def editar_usuario(usuario_id):
    res = check_access_or_redirect("usuarios")
    if res: return res

    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    rol = request.form.get("rol", "").strip()
    password = request.form.get("password", "").strip()

    nuevo_password = hash_password(password) if password else None

    usuario_manager.actualizar_usuario(usuario_id, username, email, rol, None, nuevo_password)
    auditoria_manager.registrar(session["user"], "Editar Usuario", "usuarios", usuario_id, f"Editó usuario: {username} (Rol: {rol})")

    flash("Usuario actualizado correctamente", "success")
    return redirect(url_for("usuarios"))

@app.route("/usuarios/toggle/<int:usuario_id>", methods=["POST"])
def toggle_usuario(usuario_id):
    res = check_access_or_redirect("usuarios")
    if res: return res

    usuario_manager.toggle(usuario_id)
    auditoria_manager.registrar(session["user"], "Cambiar Estado Usuario", "usuarios", usuario_id, f"Cambió estado de usuario ID: {usuario_id}")
    flash("Estado del usuario actualizado.", "success")
    return redirect(url_for("usuarios"))

# -----------------------------
# AUDITORÍA
# -----------------------------
@app.route("/auditoria")
def auditoria():
    res = check_access_or_redirect("auditoria")
    if res: return res

    logs = auditoria_manager.obtener_todos()
    return render_template("auditoria.html", logs=logs)

# -----------------------------
# FUNCIÓN PARA DEBUG DE ROLES
# -----------------------------
@app.route("/debug/rol")
def debug_rol():
    """Ruta temporal para debug - remover en producción"""
    if "user" not in session:
        return "No hay sesión activa"
    
    info = {
        "usuario": session.get("user"),
        "rol_original": session.get("rol"),
        "rol_normalizado": session.get("rol_normalizado"),
        "permisos": {}
    }
    
    modulos = ["clientes", "mascotas", "facturas", "historial", "recordatorios", "servicios", "usuarios", "auditoria"]
    for modulo in modulos:
        info["permisos"][modulo] = verificar_acceso(modulo)
    
    return jsonify(info)

# -----------------------------
# INICIO APP
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)