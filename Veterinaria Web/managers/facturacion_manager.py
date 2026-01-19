import os
import tempfile
from datetime import datetime

class FacturacionManager:
    def __init__(self, db):
        self.db = db
        self._verificar_tablas()

    def _verificar_tablas(self):
        """Verifica y crea las tablas necesarias si no existen."""
        try:
            print("Verificando esquema de base de datos...")
            
            # 1. Verificar si existe la tabla factura_detalle
            cur = self.db.ejecutar("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='factura_detalle'
            """)
            tabla_existe = cur.fetchone() is not None
            
            if not tabla_existe:
                print("Creando tabla factura_detalle...")
                self.db.ejecutar("""
                    CREATE TABLE factura_detalle (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        factura_id INTEGER NOT NULL,
                        servicio_id INTEGER NOT NULL,
                        precio REAL NOT NULL,
                        cantidad INTEGER DEFAULT 1,
                        FOREIGN KEY (factura_id) REFERENCES facturas(id),
                        FOREIGN KEY (servicio_id) REFERENCES servicios(id)
                    )
                """)
                print("✅ Tabla factura_detalle creada")
            else:
                # Verificar si tiene la columna cantidad
                cur = self.db.ejecutar("PRAGMA table_info(factura_detalle)")
                columnas = [row[1] for row in cur.fetchall()]
                
                if 'cantidad' not in columnas:
                    print("Agregando columna 'cantidad' a factura_detalle...")
                    self.db.ejecutar("ALTER TABLE factura_detalle ADD COLUMN cantidad INTEGER DEFAULT 1")
                    print("✅ Columna 'cantidad' agregada")
            
            # 2. Verificar columnas en tabla facturas
            cur = self.db.ejecutar("PRAGMA table_info(facturas)")
            columnas_facturas = [row[1] for row in cur.fetchall()]
            
            if 'estado' not in columnas_facturas:
                print("Agregando columna 'estado' a facturas...")
                self.db.ejecutar("ALTER TABLE facturas ADD COLUMN estado TEXT DEFAULT 'pendiente'")
                print("✅ Columna 'estado' agregada")
            
            if 'total_pagado' not in columnas_facturas:
                print("Agregando columna 'total_pagado' a facturas...")
                self.db.ejecutar("ALTER TABLE facturas ADD COLUMN total_pagado REAL DEFAULT 0")
                print("✅ Columna 'total_pagado' agregada")
                
            print("✅ Verificación de esquema completada")
            
        except Exception as e:
            print(f"❌ Error verificando/actualizando esquema: {e}")
            raise

    def servicios(self):
        """Obtiene todos los servicios disponibles."""
        try:
            cur = self.db.ejecutar("SELECT id, nombre, categoria, precio FROM servicios ORDER BY nombre ASC")
            return cur.fetchall()
        except Exception as e:
            print(f"Error obteniendo servicios: {e}")
            return []

    def listar_clientes(self):
        """Obtiene lista de clientes para el select."""
        try:
            cur = self.db.ejecutar("""
                SELECT id, nombre || ' ' || apellido AS nombre_completo, 
                       telefono, email, direccion
                FROM clientes 
                ORDER BY nombre, apellido
            """)
            return cur.fetchall()
        except Exception as e:
            print(f"Error obteniendo clientes: {e}")
            return []

    def listar_mascotas(self, cliente_id: int):
        """Obtiene mascotas de un cliente específico."""
        try:
            cur = self.db.ejecutar("""
                SELECT id, nombre, especie, raza, cliente_id 
                FROM mascotas 
                WHERE cliente_id = ? 
                ORDER BY nombre
            """, (cliente_id,))
            return cur.fetchall()
        except Exception as e:
            print(f"Error obteniendo mascotas para cliente {cliente_id}: {e}")
            return []

    def crear_factura(self, cliente_id: int, mascota_id: int, servicio_ids: list) -> int:
        """Crea una nueva factura con validaciones completas."""
        try:
            # Validaciones
            if not cliente_id or not mascota_id:
                raise ValueError("Cliente y mascota son obligatorios")
            
            if not servicio_ids:
                raise ValueError("Debes seleccionar al menos un servicio")

            # Verificar que cliente existe
            cur_cliente = self.db.ejecutar("SELECT id FROM clientes WHERE id = ?", (cliente_id,))
            if not cur_cliente.fetchone():
                raise ValueError(f"Cliente {cliente_id} no encontrado")

            # Verificar que mascota existe y pertenece al cliente
            cur_mascota = self.db.ejecutar("""
                SELECT id FROM mascotas 
                WHERE id = ? AND cliente_id = ?
            """, (mascota_id, cliente_id))
            if not cur_mascota.fetchone():
                raise ValueError(f"Mascota {mascota_id} no encontrada o no pertenece al cliente")

            # Obtener precios de servicios
            servicio_ids = [int(sid) for sid in servicio_ids]  # Asegurar que sean enteros
            qmarks = ",".join(["?"] * len(servicio_ids))
            cur_servicios = self.db.ejecutar(
                f"SELECT id, precio FROM servicios WHERE id IN ({qmarks})", 
                tuple(servicio_ids)
            )
            precios = dict(cur_servicios.fetchall())
            
            if len(precios) != len(servicio_ids):
                raise ValueError("Algunos servicios no fueron encontrados")

            # Calcular total
            subtotal = sum(precios[sid] for sid in servicio_ids)
            iva = subtotal * 0.19
            total = subtotal + iva

            # Crear factura
            fecha_actual = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            cur_factura = self.db.ejecutar("""
                INSERT INTO facturas (cliente_id, mascota_id, fecha, total, estado, pagada, total_pagado) 
                VALUES (?, ?, ?, ?, 'pendiente', 0, 0)
            """, (cliente_id, mascota_id, fecha_actual, total))

            factura_id = cur_factura.lastrowid
            
            # Agregar detalles de servicios
            for sid in servicio_ids:
                self.db.ejecutar("""
                    INSERT INTO factura_detalle (factura_id, servicio_id, precio, cantidad) 
                    VALUES (?, ?, ?, 1)
                """, (factura_id, sid, precios[sid]))

            print(f"✅ Factura {factura_id} creada exitosamente. Total: ${total:,.0f}")
            return factura_id

        except Exception as e:
            print(f"❌ Error creando factura: {e}")
            raise

    def obtener_facturas(self):
        """Obtiene todas las facturas con información completa."""
        try:
            query = """
                SELECT 
                    f.id,
                    c.nombre || ' ' || c.apellido AS cliente_nombre,
                    m.nombre AS mascota_nombre,
                    f.fecha,
                    f.total,
                    COALESCE(f.estado, CASE WHEN f.pagada = 1 THEN 'pagada' ELSE 'pendiente' END) AS estado,
                    GROUP_CONCAT(s.nombre, ', ') AS servicios,
                    COUNT(DISTINCT fd.servicio_id) AS cantidad_servicios
                FROM facturas f
                JOIN clientes c ON f.cliente_id = c.id
                JOIN mascotas m ON f.mascota_id = m.id
                LEFT JOIN factura_detalle fd ON f.id = fd.factura_id
                LEFT JOIN servicios s ON fd.servicio_id = s.id
                GROUP BY f.id, c.nombre, c.apellido, m.nombre, f.fecha, f.total, f.estado, f.pagada
                ORDER BY f.fecha DESC
            """
            result = self.db.ejecutar(query).fetchall()
            print(f"📋 Obtenidas {len(result)} facturas")
            return result
            
        except Exception as e:
            print(f"❌ Error obteniendo facturas: {e}")
            return []

    def obtener_metricas_dia(self):
        """Obtiene métricas del día actual."""
        try:
            hoy = datetime.now().strftime('%Y-%m-%d')
            
            # Facturas de hoy
            cur_hoy = self.db.ejecutar("""
                SELECT COUNT(*), COALESCE(SUM(total), 0) 
                FROM facturas 
                WHERE DATE(fecha) = ?
            """, (hoy,))
            
            facturas_hoy, total_dia = cur_hoy.fetchone()
            facturas_hoy = facturas_hoy or 0
            total_dia = total_dia or 0.0

            # Promedio
            promedio = total_dia / facturas_hoy if facturas_hoy > 0 else 0.0

            # Total servicios disponibles
            cur_servicios = self.db.ejecutar("SELECT COUNT(*) FROM servicios")
            total_servicios = cur_servicios.fetchone()[0] or 0

            return {
                'facturas_hoy': facturas_hoy,
                'total_dia': float(total_dia),
                'promedio': float(promedio),
                'total_servicios': total_servicios
            }

        except Exception as e:
            print(f"❌ Error calculando métricas: {e}")
            return {
                'facturas_hoy': 0,
                'total_dia': 0.0,
                'promedio': 0.0,
                'total_servicios': 0
            }

    def eliminar(self, factura_id):
        """Elimina una factura y sus detalles."""
        try:
            # Eliminar detalles primero
            self.db.ejecutar("DELETE FROM factura_detalle WHERE factura_id = ?", (factura_id,))
            # Eliminar factura
            self.db.ejecutar("DELETE FROM facturas WHERE id = ?", (factura_id,))
            print(f"✅ Factura {factura_id} eliminada")
        except Exception as e:
            print(f"❌ Error eliminando factura {factura_id}: {e}")
            raise

    def marcar_pagada(self, factura_id):
        """Marca una factura como pagada."""
        try:
            self.db.ejecutar("""
                UPDATE facturas 
                SET pagada = 1, estado = 'pagada', total_pagado = total 
                WHERE id = ?
            """, (factura_id,))
            print(f"✅ Factura {factura_id} marcada como pagada")
        except Exception as e:
            print(f"❌ Error marcando factura {factura_id} como pagada: {e}")
            raise

    def obtener_factura_completa(self, factura_id):
        """Obtiene información completa de una factura específica para PDF y detalles."""
        try:
            print(f"Obteniendo factura completa para ID: {factura_id}")
            
            # Información básica de la factura con JOIN
            query_factura = """
                SELECT 
                    f.id,
                    f.fecha,
                    f.total,
                    COALESCE(f.estado, CASE WHEN f.pagada = 1 THEN 'pagada' ELSE 'pendiente' END) as estado,
                    c.nombre || ' ' || c.apellido AS cliente_nombre,
                    c.telefono,
                    c.email,
                    c.direccion,
                    m.nombre AS mascota_nombre,
                    m.especie,
                    m.raza,
                    f.cliente_id,
                    f.mascota_id
                FROM facturas f
                LEFT JOIN clientes c ON f.cliente_id = c.id
                LEFT JOIN mascotas m ON f.mascota_id = m.id
                WHERE f.id = ?
            """
            
            cur_factura = self.db.ejecutar(query_factura, (factura_id,))
            factura_row = cur_factura.fetchone()
            
            if not factura_row:
                print(f"❌ Factura {factura_id} no encontrada")
                return None

            print(f"✅ Datos base de factura obtenidos: {factura_row}")

            # Convertir a diccionario para facilitar el acceso
            if hasattr(factura_row, 'keys'):
                factura_data = dict(factura_row)
            else:
                # Si es tupla, mapear manualmente
                factura_data = {
                    'id': factura_row[0],
                    'fecha': factura_row[1],
                    'total': factura_row[2],
                    'estado': factura_row[3],
                    'cliente_nombre': factura_row[4],
                    'telefono': factura_row[5],
                    'email': factura_row[6],
                    'direccion': factura_row[7],
                    'mascota_nombre': factura_row[8],
                    'especie': factura_row[9],
                    'raza': factura_row[10],
                    'cliente_id': factura_row[11],
                    'mascota_id': factura_row[12]
                }

            # Obtener servicios de la factura
            try:
                query_servicios = """
                    SELECT 
                        s.id,
                        s.nombre,
                        s.categoria,
                        fd.precio,
                        COALESCE(fd.cantidad, 1) as cantidad
                    FROM factura_detalle fd
                    JOIN servicios s ON fd.servicio_id = s.id
                    WHERE fd.factura_id = ?
                    ORDER BY s.nombre
                """
                
                cur_servicios = self.db.ejecutar(query_servicios, (factura_id,))
                servicios_rows = cur_servicios.fetchall()
                
                if servicios_rows:
                    servicios_lista = []
                    servicios_nombres = []
                    
                    for servicio_row in servicios_rows:
                        if hasattr(servicio_row, 'keys'):
                            servicio_dict = dict(servicio_row)
                        else:
                            servicio_dict = {
                                'id': servicio_row[0],
                                'nombre': servicio_row[1],
                                'categoria': servicio_row[2],
                                'precio': servicio_row[3],
                                'cantidad': servicio_row[4]
                            }
                        
                        servicios_lista.append(servicio_dict)
                        servicios_nombres.append(servicio_dict['nombre'])
                    
                    factura_data['servicios_detalle'] = servicios_lista
                    factura_data['servicios'] = ', '.join(servicios_nombres)
                    
                    print(f"✅ Servicios obtenidos: {len(servicios_lista)} servicios")
                else:
                    print("⚠️ No se encontraron servicios específicos, usando default")
                    factura_data['servicios_detalle'] = []
                    factura_data['servicios'] = 'Consulta General'
                    
            except Exception as e:
                print(f"⚠️ Error obteniendo servicios: {e}")
                factura_data['servicios_detalle'] = []
                factura_data['servicios'] = 'Consulta General'

            # Agregar campos adicionales para compatibilidad
            factura_data['cliente'] = factura_data['cliente_nombre']  # Alias
            factura_data['mascota'] = factura_data['mascota_nombre']   # Alias
            
            print(f"📦 Factura completa procesada: ID={factura_data['id']}, Total=${factura_data['total']}")
            return factura_data

        except Exception as e:
            print(f"❌ Error obteniendo factura completa {factura_id}: {e}")
            import traceback
            traceback.print_exc()
            return None