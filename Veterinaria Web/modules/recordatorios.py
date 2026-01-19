# modules/recordatorios.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from managers.recordatorio_manager import RecordatorioManager
from modules.theme import ModernVetTheme
from config_correo import CorreoManager

class RecordatoriosUI(tk.Frame):
    """Interfaz modernizada para programar y gestionar recordatorios (citas)."""

    def __init__(self, parent, db):
        super().__init__(parent, bg=ModernVetTheme.COLORS['background'])
        self.manager = RecordatorioManager(db)
        self.db = db
        self._build_ui()
        # cargar records al inicio
        self._cargar_recordatorios()

    def _build_ui(self):
        main = tk.Frame(self, bg=ModernVetTheme.COLORS['background'])
        main.pack(fill='both', expand=True, padx=20, pady=20)

        # Header
        header = tk.Frame(main, bg=ModernVetTheme.COLORS['background'])
        header.pack(fill='x', pady=(0, 12))
        tk.Label(header, text="⏰ Citas / Recordatorios",
                 font=('Segoe UI', 18, 'bold'),
                 bg=ModernVetTheme.COLORS['background'],
                 fg=ModernVetTheme.COLORS['text_primary']).pack(side='left')

        actions = tk.Frame(header, bg=ModernVetTheme.COLORS['background'])
        actions.pack(side='right')
        tk.Button(actions, text="🔄 Refrescar", font=('Segoe UI', 10),
                  bg=ModernVetTheme.COLORS['card_bg'],
                  fg=ModernVetTheme.COLORS['text_primary'],
                  relief='solid', bd=1, padx=12, pady=8,
                  command=self._cargar_recordatorios).pack(side='right', padx=(6, 0))
        tk.Button(actions, text="➕ Nuevo", font=('Segoe UI', 10, 'bold'),
                  bg=ModernVetTheme.COLORS['primary'], fg='white',
                  relief='flat', padx=12, pady=8,
                  command=self._abrir_nuevo_recordatorio).pack(side='right', padx=6)

        # Grid: left = form, right = lista
        content = tk.Frame(main, bg=ModernVetTheme.COLORS['background'])
        content.pack(fill='both', expand=True)

        

        # --- Card: Lista de recordatorios a la derecha ---
        list_card = tk.Frame(content, bg=ModernVetTheme.COLORS['card_bg'], bd=0, relief='flat')
        list_card.pack(side='left', fill='both', expand=True, pady=6)

        top_list = tk.Frame(list_card, bg=ModernVetTheme.COLORS['card_bg'])
        top_list.pack(fill='x', padx=12, pady=(12, 6))
        tk.Label(top_list, text="Recordatorios Programados",
                 font=('Segoe UI', 12, 'bold'),
                 bg=ModernVetTheme.COLORS['card_bg'],
                 fg=ModernVetTheme.COLORS['text_primary']).pack(side='left')

        # search small
        search_frame = tk.Frame(top_list, bg=ModernVetTheme.COLORS['card_bg'])
        search_frame.pack(side='right')
        tk.Label(search_frame, text="Buscar:", bg=ModernVetTheme.COLORS['card_bg']).pack(side='left', padx=(0,6))
        self.search_entry = tk.Entry(search_frame, width=20, bd=3, relief='flat')
        self.search_entry.pack(side='left')
        tk.Button(search_frame, text="🔎", bg=ModernVetTheme.COLORS['card_bg'],
                  relief='solid', bd=1, command=self._buscar).pack(side='left', padx=(6,0))

        # treeview
        table_frame = tk.Frame(list_card, bg=ModernVetTheme.COLORS['card_bg'])
        table_frame.pack(fill='both', expand=True, padx=12, pady=(0, 12))

        cols = ('id', 'cliente', 'mascota', 'especie_raza', 'email', 'servicio', 'fecha')
        self.tree = ttk.Treeview(table_frame, columns=cols, show='headings', style='Modern.Treeview')

        self.tree.heading('id', text='ID Recordatorio')
        self.tree.heading('cliente', text='Cliente')
        self.tree.heading('mascota', text='Mascota')
        self.tree.heading('especie_raza', text='Especie / Raza')
        self.tree.heading('email', text='Servicio')
        self.tree.heading('servicio', text='Fecha')
        self.tree.heading('fecha', text='Correo')

        # Ajustar tamaños
        self.tree.column('id', width=60, anchor='center')
        self.tree.column('cliente', width=220, anchor='w')
        self.tree.column('mascota', width=180, anchor='w')
        self.tree.column('especie_raza', width=160, anchor='center')
        self.tree.column('email', width=220, anchor='w')
        self.tree.column('servicio', width=160, anchor='w')
        self.tree.column('fecha', width=120, anchor='center')


        yscroll = ttk.Scrollbar(table_frame, orient='vertical', command=self.tree.yview)
        xscroll = ttk.Scrollbar(table_frame, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

        self.tree.pack(side='left', fill='both', expand=True)
        yscroll.pack(side='right', fill='y')
        xscroll.pack(side='bottom', fill='x')

        # acciones debajo
        actions_row = tk.Frame(list_card, bg=ModernVetTheme.COLORS['card_bg'])
        actions_row.pack(fill='x', padx=12, pady=(6,12))
        tk.Button(actions_row, text="✏️ Editar", bg=ModernVetTheme.COLORS['primary'],
                  fg='white', relief='flat', command=self._editar_seleccion).pack(side='left', padx=6)
        tk.Button(actions_row, text="🗑️ Eliminar", bg=ModernVetTheme.COLORS['danger'],
                  fg='white', relief='flat', command=self._eliminar_seleccion).pack(side='left', padx=6)
        tk.Button(actions_row, text="📤 Enviar pendientes", bg=ModernVetTheme.COLORS['secondary'],
                  fg='white', relief='flat', command=self._enviar).pack(side='right', padx=6)

        # doble click para ver detalle / editar
        self.tree.bind('<Double-1>', lambda e: self._editar_seleccion())

    # -----------------------
    # Métodos (todos dentro de la clase)
    # -----------------------
    def _abrir_nuevo_recordatorio(self):
        """Abre un modal para crear un recordatorio con selección de cliente, mascota y servicio."""
        win = tk.Toplevel(self)
        win.title("Nuevo Recordatorio")
        win.configure(bg=ModernVetTheme.COLORS['card_bg'])
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.geometry("460x320")

        frame = tk.Frame(win, bg=ModernVetTheme.COLORS['card_bg'])
        frame.pack(fill='both', expand=True, padx=16, pady=12)

        # ===== Datos de ejemplo de servicios =====
        servicios = [
            ("Consulta general", "Consulta", 40000.0),
            ("Vacunación", "Preventivo", 60000.0),
            ("Desparasitación", "Preventivo", 35000.0),
            ("Profilaxis dental", "Procedimiento", 120000.0),
            ("Radiografía", "Imagenología", 90000.0),
            ("Ecografía", "Imagenología", 110000.0),
        ]
        servicios_display = [f"{s[0]} ({s[1]}) - ${s[2]:,.0f}" for s in servicios]
        servicio_map = {s[0]: s for s in servicios}

        # ====== Cliente ======
        tk.Label(frame, text="Cliente:", bg=ModernVetTheme.COLORS['card_bg']).grid(row=0, column=0, sticky='e', pady=6, padx=6)

        clientes_combo = ttk.Combobox(frame, state="readonly", width=35)
        clientes_combo.grid(row=0, column=1, pady=6)

        mascotas_combo = ttk.Combobox(frame, state="readonly", width=35)
        mascotas_combo.grid(row=1, column=1, pady=6)

        # Cargar clientes desde BD
        clientes_map = {}  # id_cliente -> (nombre, apellido)
        try:
            for row in self.db.consultar("SELECT id, nombre, apellido FROM clientes"):
                etiqueta = f"{row[0]} - {row[1]} {row[2]}"
                clientes_map[etiqueta] = row[0]
            clientes_combo['values'] = list(clientes_map.keys())
            if clientes_map:
                clientes_combo.current(0)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudieron cargar clientes: {e}")

        def cargar_mascotas(event=None):
            mascotas_combo.set("")
            mascotas_combo['values'] = []
            etiqueta = clientes_combo.get()
            if not etiqueta:
                return
            id_cliente = clientes_map.get(etiqueta)
            try:
                mascotas = self.db.consultar(
                    "SELECT id, nombre FROM mascotas WHERE cliente_id = ?", (id_cliente,)
                )
                if mascotas:
                    values = [f"{m[0]} - {m[1]}" for m in mascotas]
                    mascotas_combo['values'] = values
                    mascotas_combo.current(0)
            except Exception as e:
                messagebox.showerror("Error", f"No se pudieron cargar mascotas: {e}")

        clientes_combo.bind("<<ComboboxSelected>>", cargar_mascotas)

        tk.Label(frame, text="Mascota:", bg=ModernVetTheme.COLORS['card_bg']).grid(row=1, column=0, sticky='e', pady=6, padx=6)

        # ===== Servicio =====
        tk.Label(frame, text="Servicio:", bg=ModernVetTheme.COLORS['card_bg']).grid(row=2, column=0, sticky='e', pady=6, padx=6)
        servicio_combo = ttk.Combobox(frame, values=servicios_display, state="readonly", width=35)
        servicio_combo.grid(row=2, column=1, pady=6)
        servicio_combo.current(0)

        # ===== Fecha =====
        tk.Label(frame, text="Fecha (YYYY-MM-DD):", bg=ModernVetTheme.COLORS['card_bg']).grid(row=3, column=0, sticky='e', pady=6, padx=6)
        e_fecha = tk.Entry(frame, width=20)
        e_fecha.grid(row=3, column=1, pady=6)

        # ===== Guardar =====
        def _guardar():
            mascota_sel = mascotas_combo.get()
            servicio_sel = servicio_combo.get()
            fecha_txt = e_fecha.get().strip()

            if not mascota_sel:
                messagebox.showerror("Validación", "Seleccione una mascota.")
                return
            if not servicio_sel:
                messagebox.showerror("Validación", "Seleccione un servicio.")
                return
            try:
                fecha = datetime.strptime(fecha_txt, "%Y-%m-%d").date()
            except Exception:
                messagebox.showerror("Validación", "Fecha inválida. Use YYYY-MM-DD.")
                return

            mascota_id = int(mascota_sel.split(" - ")[0])
            servicio_nombre = servicio_sel.split(" (")[0]  # extraer solo el nombre

            try:
                if hasattr(self.manager, "programar"):
                    self.manager.programar(mascota_id, servicio_nombre, fecha)
                elif hasattr(self.manager, "crear"):
                    self.manager.crear(mascota_id, servicio_nombre, fecha)
                else:
                    raise RuntimeError("El manager no implementa 'programar' ni 'crear'.")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo crear recordatorio: {e}")
                return

            messagebox.showinfo("Éxito", "Recordatorio creado.")
            win.destroy()
            self._cargar_recordatorios()

        tk.Button(frame, text="💾 Crear", bg=ModernVetTheme.COLORS['primary'], fg='white', command=_guardar).grid(row=4, column=0, columnspan=2, pady=(14, 0))

    def _mostrar_mensaje(self, titulo, mensaje, tipo="info"):
        """Muestra un mensaje estilo moderno (info, warning, error)"""
        colores = {
            "info": ModernVetTheme.COLORS['primary'],
            "warning": ModernVetTheme.COLORS['warning'],
            "error": ModernVetTheme.COLORS['danger']
        }
        bg_color = ModernVetTheme.COLORS['card_bg']
        fg_color = colores.get(tipo, ModernVetTheme.COLORS['primary'])

        ventana = tk.Toplevel(self)
        ventana.title(titulo)
        ventana.geometry("400x180")
        ventana.resizable(False, False)
        ventana.configure(bg=bg_color)

        # Centrar ventana
        ventana.update_idletasks()
        x = (ventana.winfo_screenwidth() - ventana.winfo_reqwidth()) // 2
        y = (ventana.winfo_screenheight() - ventana.winfo_reqheight()) // 2
        ventana.geometry(f"+{x}+{y}")

        # Contenedor principal
        frame = tk.Frame(ventana, bg=bg_color, padx=20, pady=20)
        frame.pack(expand=True, fill='both')

        # Título
        tk.Label(frame, text=titulo,
            font=("Segoe UI", 14, "bold"),
            bg=bg_color, fg=fg_color).pack(pady=(0, 10))

        # Mensaje
        tk.Label(frame, text=mensaje,
            font=("Segoe UI", 10),
            bg=bg_color, fg=ModernVetTheme.COLORS['text_primary'],
            wraplength=350, justify="center").pack(pady=(0, 20))

        # Botón de cerrar
        tk.Button(frame, text="OK",
            bg=ModernVetTheme.COLORS['primary'],
            fg='white',
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=20, pady=10,
            cursor="hand2",
            command=ventana.destroy).pack()
    
        ventana.grab_set()  # Bloquea interacción con la ventana principal
        ventana.focus_force()

    def _programar(self):
        try:
            mid = int(self.e_mid.get().strip())
        except Exception:
            messagebox.showerror("Validación", "ID Mascota inválido.")
            return
        tipo = self.e_tipo.get().strip()
        if not tipo:
            messagebox.showerror("Validación", "Ingrese tipo.")
            return
        try:
            fecha = datetime.strptime(self.e_fecha.get().strip(), "%Y-%m-%d").date()
        except Exception:
            messagebox.showerror("Validación", "Fecha inválida. Use YYYY-MM-DD.")
            return

        try:
            self.manager.programar(mid, tipo, fecha)
        except Exception as e:
            try:
                self.manager.crear(mid, tipo, fecha)
            except Exception:
                messagebox.showerror("Error", f"No se pudo programar: {e}")
                return

        messagebox.showinfo("Éxito", "Recordatorio programado.")
        self.e_mid.delete(0, 'end'); self.e_tipo.delete(0, 'end'); self.e_fecha.delete(0, 'end')
        self._cargar_recordatorios()

    def _cargar_recordatorios(self):
        try:
            items = self.manager.listar()
        except Exception as e:
            items = []
            print("Error cargando recordatorios:", e)

        # limpiar tabla
        for r in self.tree.get_children():
            self.tree.delete(r)

        for rid, cliente_id, mascota_id, servicio, fecha, hora, email in items:
            self.tree.insert("", "end", values=(rid, cliente_id, mascota_id, servicio, fecha, hora, email))


    def _buscar(self):
        criterio = self.search_entry.get().strip().lower()
        if not criterio:
            self._cargar_recordatorios()
            return
        for r in self.tree.get_children():
            vals = self.tree.item(r, "values")
            if any(criterio in str(v).lower() for v in vals):
                self.tree.reattach(r, '', 'end')
            else:
                self.tree.detach(r)

    def _editar_seleccion(self):
        sel = self.tree.selection()
        if not sel:
            self._mostrar_mensaje("Atención", "Seleccione un recordatorio para editar.", tipo="warning")
            return

        vals = self.tree.item(sel[0], "values")
        rid, cliente_id, mascota_id, servicio, fecha, estado = vals[:6]

        # Crear ventana de edición
        win = tk.Toplevel(self)
        win.title("Editar Recordatorio")
        win.configure(bg=ModernVetTheme.COLORS['card_bg'])
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.geometry("500x320")

        card = tk.Frame(win, bg=ModernVetTheme.COLORS['card_bg'], padx=20, pady=20, relief='raised', bd=1)
        card.pack(expand=True, fill='both', padx=10, pady=10)

        # ===== Cliente =====
        tk.Label(card, text="Cliente:", bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['text_primary']).grid(row=0, column=0, sticky='e', pady=8)
        clientes_map = {}
        cliente_combo = ttk.Combobox(card, state='readonly', width=35)
        cliente_combo.grid(row=0, column=1, pady=8)

        # cargar clientes desde la DB
        try:
            for row in self.db.consultar("SELECT id, nombre, apellido FROM clientes ORDER BY nombre"):
                etiqueta = f"{row[0]} - {row[1]} {row[2]}"
                clientes_map[etiqueta] = row[0]
            cliente_combo['values'] = list(clientes_map.keys())
            # seleccionar cliente actual
            for k,v in clientes_map.items():
                if v == int(cliente_id):
                    cliente_combo.set(k)
                    break
        except Exception as e:
            messagebox.showerror("Error", f"No se pudieron cargar clientes: {e}")

        # ===== Mascota =====
        tk.Label(card, text="Mascota:", bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['text_primary']).grid(row=1, column=0, sticky='e', pady=8)
        mascota_combo = ttk.Combobox(card, state='readonly', width=35)
        mascota_combo.grid(row=1, column=1, pady=8)

        def cargar_mascotas(event=None):
            mascota_combo.set("")
            mascota_combo['values'] = []
            cliente_sel = cliente_combo.get()
            if not cliente_sel:
                return
            id_cliente = clientes_map.get(cliente_sel)
            mascotas = self.db.consultar("SELECT id, nombre FROM mascotas WHERE cliente_id = ?", (id_cliente,))
            values = [f"{m[0]} - {m[1]}" for m in mascotas]
            mascota_combo['values'] = values
            for m in values:
                if m.startswith(str(mascota_id)):
                    mascota_combo.set(m)
                    break

        cliente_combo.bind("<<ComboboxSelected>>", cargar_mascotas)
        cargar_mascotas()  # cargar al iniciar

        # ===== Servicio =====
        tk.Label(card, text="Servicio:", bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['text_primary']).grid(row=2, column=0, sticky='e', pady=8)
        servicios = [
            "Consulta general", "Vacunación", "Desparasitación", "Profilaxis dental", "Radiografía", "Ecografía"
        ]
        servicio_combo = ttk.Combobox(card, values=sorted(servicios), state='readonly', width=35)
        servicio_combo.grid(row=2, column=1, pady=8)
        servicio_combo.set(servicio)

        # ===== Fecha =====
        tk.Label(card, text="Fecha (YYYY-MM-DD):", bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['text_primary']).grid(row=3, column=0, sticky='e', pady=8)
        e_fecha = tk.Entry(card, width=28)
        e_fecha.grid(row=3, column=1, pady=8)
        e_fecha.insert(0, fecha)

        # ===== Guardar =====
        def _guardar_edicion():
            cliente_sel = cliente_combo.get().strip()
            mascota_sel = mascota_combo.get().strip()
            servicio_sel = servicio_combo.get().strip()
            fecha_txt = e_fecha.get().strip()

            if not cliente_sel or not mascota_sel or not servicio_sel or not fecha_txt:
                self._mostrar_mensaje("Atención", "Complete todos los campos.", tipo="warning")
                return
            try:
                new_fecha = datetime.strptime(fecha_txt, "%Y-%m-%d").date()
            except Exception:
                self._mostrar_mensaje("Error", "Formato de fecha inválido.", tipo="error")
                return

            new_mascota_id = int(mascota_sel.split(" - ")[0])

            try:
                if hasattr(self.manager, "actualizar"):
                    self.manager.actualizar(rid, new_mascota_id, servicio_sel, new_fecha)
                elif hasattr(self.manager, "editar"):
                    self.manager.editar(rid, new_mascota_id, servicio_sel, str(new_fecha))
                else:
                    raise RuntimeError("El manager no implementa método de actualización.")
            except Exception as e:
                self._mostrar_mensaje("Error", f"No se pudo actualizar: {e}", tipo="error")
                return

            self._mostrar_mensaje("Éxito", "Recordatorio actualizado correctamente.", tipo="info")
            win.destroy()
            self._cargar_recordatorios()

        ttk.Button(card, text="💾 Guardar", style='Primary.TButton', command=_guardar_edicion).grid(row=5, column=0, columnspan=2, pady=(12,0))

    def _get_lista_mascotas(self):
        """Retorna lista de mascotas como 'ID - Nombre' para el Combobox"""
        if hasattr(self.manager, "listar_mascotas"):
            return [f"{m['id']}-{m['nombre']}" for m in self.manager.listar_mascotas()]
        return []

    def _confirmar_eliminacion(self, nombre_mascota, fecha):
        """Muestra ventana de confirmación personalizada. Devuelve True si confirma, False si cancela."""
        resultado = {"confirmado": False}  # usamos dict para poder modificar dentro del closure

        ventana = tk.Toplevel(self)
        ventana.title("Confirmar eliminación")
        ventana.geometry("450x200")
        ventana.resizable(False, False)
        ventana.configure(bg=ModernVetTheme.COLORS['card_bg'])

        # Centrar ventana
        ventana.update_idletasks()
        x = (ventana.winfo_screenwidth() - ventana.winfo_reqwidth()) // 2
        y = (ventana.winfo_screenheight() - ventana.winfo_reqheight()) // 2
        ventana.geometry(f"+{x}+{y}")

        # Contenedor
        frame = tk.Frame(ventana, bg=ModernVetTheme.COLORS['card_bg'], padx=20, pady=20)
        frame.pack(expand=True, fill='both')

        # Título
        tk.Label(frame, text="Confirmar eliminación",
             font=("Segoe UI", 14, "bold"),
             bg=ModernVetTheme.COLORS['card_bg'],
             fg=ModernVetTheme.COLORS['danger']).pack(pady=(0, 15))

        # Mensaje
        tk.Label(frame,
             text=f"¿Eliminar el recordatorio de {nombre_mascota} el {fecha}?",
             font=("Segoe UI", 11),
             bg=ModernVetTheme.COLORS['card_bg'],
             fg=ModernVetTheme.COLORS['text_primary'],
             wraplength=400,
             justify="center").pack(pady=(0, 20))

        # Botones
        btn_frame = tk.Frame(frame, bg=ModernVetTheme.COLORS['card_bg'])
        btn_frame.pack()

        def confirmar():
            resultado["confirmado"] = True
            ventana.destroy()

        def cancelar():
            ventana.destroy()

        tk.Button(btn_frame, text="Sí",
              bg=ModernVetTheme.COLORS['danger'],
              fg='white',
              font=("Segoe UI", 10, "bold"),
              relief="flat",
              padx=20, pady=10,
              cursor="hand2",
              command=confirmar).pack(side='left', padx=10)

        tk.Button(btn_frame, text="No",
              bg=ModernVetTheme.COLORS['primary'],
              fg='white',
              font=("Segoe UI", 10, "bold"),
              relief="flat",
              padx=20, pady=10,
              cursor="hand2",
              command=cancelar).pack(side='left', padx=10)

        ventana.grab_set()
        ventana.focus_force()
        self.wait_window(ventana)  # Espera a que se cierre la ventana

        return resultado["confirmado"]

    def _eliminar_seleccion(self):
        """Elimina el recordatorio seleccionado en el Treeview y en la base de datos"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione un recordatorio para eliminar.")
            return

        # Obtener datos del seleccionado
        vals = self.tree.item(sel[0], "values")
        rid = vals[0]
        nombre_mascota = vals[2]  # ejemplo, puedes ajustar según columnas
        fecha = vals[3]

        # Confirmación con info clara
        if not self._confirmar_eliminacion(nombre_mascota, fecha):
            return


        try:
            self.manager.eliminar(rid)
        except Exception as e:
            self._mostrar_mensaje("Error", f"No se pudo eliminar el recordatorio:\n{e}", tipo="error")
            return

        # Eliminar del Treeview
        self.tree.delete(sel[0])
        self._mostrar_mensaje("Éxito", f"Recordatorio de {nombre_mascota} eliminado correctamente.", tipo="info")

    def _enviar(self):
        """Abre un submódulo para elegir cómo enviar correos usando CorreoManager."""
        import tkinter as tk
        from tkinter import ttk, messagebox

        # Importar CorreoManager (ajusta el import si ya lo tienes en el mismo módulo)
        try:
            # Si la clase CorreoManager está en otro archivo, reemplaza por: from config_correo import CorreoManager
            CorreoManager  # noqa: just to see if it's already in scope
        except NameError:
            from config_correo import CorreoManager  # <-- cambia 'config_correo' por el nombre real si es distinto

        # Instancia del gestor de correos (usa veterianaria.db por defecto y credenciales fijas)
        try:
            correo_mgr = CorreoManager()
        except Exception as e:
            messagebox.showerror("Correo", f"No se pudo iniciar el gestor de correos:\n{e}")
            return

        # Ventana modal
        win = tk.Toplevel(self)
        win.title("📤 Enviar Recordatorios / Correos")
        win.configure(bg=ModernVetTheme.COLORS['card_bg'])
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.geometry("620x460")

        # Cerrar: asegurarse de cerrar la conexión del CorreoManager
        def _on_close():
            try:
                correo_mgr.cerrar()
            except Exception:
                pass
            win.destroy()
        win.protocol("WM_DELETE_WINDOW", _on_close)

        frame = tk.Frame(win, bg=ModernVetTheme.COLORS['card_bg'])
        frame.pack(fill='both', expand=True, padx=20, pady=20)

        # Título
        tk.Label(
            frame,
            text="Opciones de Envío",
            font=('Segoe UI', 14, 'bold'),
            bg=ModernVetTheme.COLORS['card_bg'],
            fg=ModernVetTheme.COLORS['text_primary']
        ).pack(anchor='w', pady=(0, 10))

        # ====== Selector de correo desde BD ======
        selector = tk.Frame(frame, bg=ModernVetTheme.COLORS['card_bg'])
        selector.pack(fill='x', pady=(4, 10))

        tk.Label(
            selector,
            text="Seleccionar destinatario:",
            bg=ModernVetTheme.COLORS['card_bg'],
            fg=ModernVetTheme.COLORS['text_primary']
        ).pack(side='left', padx=(0, 10))

        # Cargar lista de clientes (id, nombre, apellido, email)
        display_items = []
        display_to_email = {}
        try:
            for row in correo_mgr.obtener_clientes():
                email = row["email"]
                if email:
                    etiqueta = f"{row['id']} - {row['nombre']} {row['apellido']} <{email}>"
                    display_items.append(etiqueta)
                    display_to_email[etiqueta] = email
        except Exception as e:
            messagebox.showerror("Correo", f"No se pudieron cargar los correos desde la BD:\n{e}")

        email_combo = ttk.Combobox(selector, values=display_items, width=50, state="readonly")
        email_combo.pack(side='left')
        if display_items:
            email_combo.current(0)

        # Botón para refrescar la lista (por si agregas clientes mientras la app está abierta)
        def _refrescar_lista():
            try:
                email_combo['values'] = ()
                display_items.clear()
                display_to_email.clear()
                for row in correo_mgr.obtener_clientes():
                    email = row["email"]
                    if email:
                        etiqueta = f"{row['id']} - {row['nombre']} {row['apellido']} <{email}>"
                        display_items.append(etiqueta)
                        display_to_email[etiqueta] = email
                email_combo['values'] = display_items
                if display_items:
                    email_combo.current(0)
                messagebox.showinfo("Correo", "Lista de destinatarios actualizada.")
            except Exception as e:
                messagebox.showerror("Correo", f"No se pudo refrescar la lista:\n{e}")

        tk.Button(
            selector,
            text="🔄",
            bg=ModernVetTheme.COLORS['card_bg'],
            fg=ModernVetTheme.COLORS['text_primary'],
            relief='solid',
            bd=1,
            command=_refrescar_lista
        ).pack(side='left', padx=8)

        # ====== Botones de acción ======
        actions = tk.Frame(frame, bg=ModernVetTheme.COLORS['card_bg'])
        actions.pack(fill='x', pady=12)

        # Área de logs
        logs_frame = tk.LabelFrame(
            frame, text="Registro de Envío",
            bg=ModernVetTheme.COLORS['card_bg'],
            fg=ModernVetTheme.COLORS['text_primary']
        )
        logs_frame.pack(fill='both', expand=True, pady=10)
        txt_logs = tk.Text(logs_frame, wrap='word', height=12)
        txt_logs.pack(fill='both', expand=True, padx=6, pady=6)

        def _mostrar_logs(logs):
            if not logs:
                logs = ["No había destinatarios."]
            txt_logs.config(state='normal')
            txt_logs.delete('1.0', 'end')
            txt_logs.insert('1.0', "\n".join(logs))
            txt_logs.config(state='disabled')

        def _enviar_a_uno():
            etiqueta = email_combo.get().strip()
            if not etiqueta:
                messagebox.showwarning("Validación", "Seleccione un destinatario.")
                return
            destinatario = display_to_email.get(etiqueta)
            if not destinatario:
                messagebox.showwarning("Validación", "El destinatario seleccionado no es válido.")
                return

            logs = []
            try:
                correo_mgr.enviar_correo(destinatario)
                logs.append(f"✅ Enviado a {destinatario}")
            except Exception as e:
                logs.append(f"❌ Error con {destinatario}: {e}")
            _mostrar_logs(logs)

        def _enviar_a_todos():
            if not display_items:
                messagebox.showinfo("Correo", "No hay destinatarios con email registrado.")
                return
            logs = []
            for etiqueta in display_items:
                destinatario = display_to_email.get(etiqueta)
                if not destinatario:
                    continue
                try:
                    correo_mgr.enviar_correo(destinatario)
                    logs.append(f"✅ Enviado a {destinatario}")
                except Exception as e:
                   logs.append(f"❌ Error con {destinatario}: {e}")
            _mostrar_logs(logs)

        tk.Button(
            actions, text="📧 Enviar al seleccionado",
            bg=ModernVetTheme.COLORS['primary'], fg='white',
            relief='flat', padx=12, pady=8, command=_enviar_a_uno
        ).pack(side='left', padx=6)

        tk.Button(
            actions, text="📤 Enviar a todos (con email)",
            bg=ModernVetTheme.COLORS['secondary'], fg='white',
            relief='flat', padx=12, pady=8, command=_enviar_a_todos
        ).pack(side='left', padx=6)

        # Botón cerrar
        tk.Button(
            frame, text="Cerrar",
            bg=ModernVetTheme.COLORS['danger'], fg='white',
            relief='flat', padx=10, pady=6,
            command=_on_close
        ).pack(pady=(6, 0))