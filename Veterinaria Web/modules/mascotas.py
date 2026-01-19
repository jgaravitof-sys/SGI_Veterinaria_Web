import tkinter as tk
from tkinter import ttk, messagebox
from models.mascota import Mascota
from managers.mascota_manager import MascotaManager
from managers.mascota_manager import MascotaManager
from modules.theme import ModernVetTheme

class MascotasUI(tk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent, bg=ModernVetTheme.COLORS['background'])
        self.db = db
        self.manager = MascotaManager(self.db)
        self.setup_ui()

    def setup_ui(self):
        main_container = tk.Frame(self, bg=ModernVetTheme.COLORS['background'])
        main_container.pack(fill='both', expand=True, padx=20, pady=20)

        header_frame = tk.Frame(main_container, bg=ModernVetTheme.COLORS['background'])
        header_frame.pack(fill='x', pady=(0, 20))

        title_frame = tk.Frame(header_frame, bg=ModernVetTheme.COLORS['background'])
        title_frame.pack(side='left')
        tk.Label(title_frame, text="🐕 Gestión de Mascotas",
                 font=('Segoe UI', 20, 'bold'),
                 bg=ModernVetTheme.COLORS['background'],
                 fg=ModernVetTheme.COLORS['text_primary']).pack(side='left')

        actions_frame = tk.Frame(header_frame, bg=ModernVetTheme.COLORS['background'])
        actions_frame.pack(side='right')
        tk.Button(actions_frame, text="➕ Nueva Mascota",
                  font=('Segoe UI', 10, 'bold'),
                  bg=ModernVetTheme.COLORS['primary'],
                  fg='white', relief='flat', padx=20, pady=10,
                  cursor='hand2', command=self.nueva_mascota).pack(side='right', padx=(10, 0))

        # Lista de mascotas
        list_frame = tk.Frame(main_container, bg=ModernVetTheme.COLORS['card_bg'])
        list_frame.pack(fill='both', expand=True)

        v_scrollbar = ttk.Scrollbar(list_frame)
        v_scrollbar.pack(side='right', fill='y')

        self.tree = ttk.Treeview(list_frame,
                                 columns=('ID', 'Nombre', 'Especie', 'Raza', 'Color', 'Tamaño', 'Año', 'Observaciones', 'Cliente'),
                                 show='headings',
                                 yscrollcommand=v_scrollbar.set,
                                 style='Modern.Treeview')

        for col, txt in zip(self.tree['columns'],
                            ['ID', '🐾 Nombre', '🦴 Especie', 'Raza', 'Color', 'Tamaño', 'Año', 'Observaciones', '👤 Cliente']):
            self.tree.heading(col, text=txt)
            self.tree.column(col, width=100 if col == 'ID' else 120)

        self.tree.pack(fill='both', expand=True, padx=20, pady=20)
        v_scrollbar.config(command=self.tree.yview)

        btn_frame = tk.Frame(list_frame, bg=ModernVetTheme.COLORS['card_bg'])
        btn_frame.pack(fill='x', padx=20, pady=(0, 10))

        tk.Button(btn_frame, text="✏️ Editar", font=('Segoe UI', 10, 'bold'),
                bg=ModernVetTheme.COLORS['primary'],
                fg='white', relief='flat', padx=20, pady=8,
                cursor='hand2', command=self._editar_mascota).pack(side='left', padx=(0, 10))

        tk.Button(btn_frame, text="🗑️ Eliminar", font=('Segoe UI', 10, 'bold'),
                bg=ModernVetTheme.COLORS['danger'],
                fg='white', relief='flat', padx=20, pady=8,
                cursor='hand2', command=self._eliminar_mascota).pack(side='left')

        self._mostrar_todos()

    def load_sample_data(self):
        sample_data = [
            (1, "Max", "Perro", "Labrador", "Marrón", "Grande", "2018", "Sano", "María González"),
            (2, "Luna", "Gato", "Siames", "Gris", "Mediano", "2020", "Vacunada", "Carlos Rodríguez"),
        ]
        for data in sample_data:
            self.tree.insert('', 'end', values=data)

    def nueva_mascota(self):
        win = tk.Toplevel(self)
        win.title("Registrar Nueva Mascota")
        win.configure(bg=ModernVetTheme.COLORS['card_bg'])
        win.geometry("420x520")

        tk.Label(win, text="🐾 Registrar Mascota", font=('Segoe UI', 16, 'bold'),
                bg=ModernVetTheme.COLORS['card_bg'],
                fg=ModernVetTheme.COLORS['primary']).pack(pady=(20, 10))

        form_frame = tk.Frame(win, bg=ModernVetTheme.COLORS['card_bg'])
        form_frame.pack(fill='both', expand=True, padx=30, pady=10)

        labels = ["Nombre", "Especie", "Raza", "Color", "Tamaño", "Año Nacimiento", "Observaciones"]
        entries = []
        for i, lbl in enumerate(labels):
            tk.Label(form_frame, text=lbl + ":", font=('Segoe UI', 10, 'bold'),
                    bg=ModernVetTheme.COLORS['card_bg'],
                    fg=ModernVetTheme.COLORS['text_primary']).grid(row=i, column=0, sticky="w", pady=8)
            e = tk.Entry(form_frame, font=('Segoe UI', 10), width=24, relief='flat', bd=3)
            e.grid(row=i, column=1, pady=8)
            entries.append(e)

        # Cliente combobox moderno
        tk.Label(form_frame, text="Cliente:", font=('Segoe UI', 10, 'bold'),
                bg=ModernVetTheme.COLORS['card_bg'],
                fg=ModernVetTheme.COLORS['text_primary']).grid(row=len(labels), column=0, sticky="w", pady=8)
        combo_clientes = ttk.Combobox(form_frame, width=24, state="readonly")
        combo_clientes.grid(row=len(labels), column=1, pady=8)
        # Cargar clientes del sistema
        clientes = self.db.ejecutar("SELECT id, nombre, apellido FROM clientes ORDER BY nombre, apellido").fetchall()
        clientes_map = {f"{c[1]} {c[2]}": c[0] for c in clientes}
        combo_clientes['values'] = list(clientes_map.keys())

        def guardar():
            try:
                nombre = entries[0].get().strip()
                especie = entries[1].get().strip()
                raza = entries[2].get().strip()
                color = entries[3].get().strip()
                tamano = entries[4].get().strip()
                anio_val = entries[5].get().strip()
                anio = int(anio_val) if anio_val.isdigit() else None
                observaciones = entries[6].get().strip()
                cliente_nombre = combo_clientes.get()
                cliente_id = clientes_map.get(cliente_nombre)

                if not nombre:
                    messagebox.showerror("Error", "El nombre de la mascota es obligatorio.")
                    return
                if not especie:
                    messagebox.showerror("Error", "La especie es obligatoria.")
                    return
                if not cliente_id:
                    messagebox.showerror("Error", "Debe seleccionar un cliente válido.")
                    return

                m = Mascota(
                    nombre=nombre,
                    especie=especie,
                    raza=raza,
                    color=color,
                    tamano=tamano,
                    anio_nacimiento=anio,
                    observaciones=observaciones,
                    cliente_id=cliente_id
                )
                self.manager.registrar(m)
                # NOTIFICAR OTRAS PESTAÑAS: evento global
                try:
                    self.winfo_toplevel().event_generate("<<MascotasActualizadas>>", when="tail")
                except Exception:
                    pass

                messagebox.showinfo("Éxito", "Mascota registrada correctamente.")
                win.destroy()
                self._mostrar_todos()
                win.destroy()
                self._mostrar_todos()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        tk.Button(win, text="💾 Registrar", font=('Segoe UI', 11, 'bold'),
                bg=ModernVetTheme.COLORS['primary'],
                fg='white', relief='flat', padx=30, pady=10,
                command=guardar).pack(pady=20)

    def _build_ui(self):
        # ----- Frame Registro -----
        frame_registro = ttk.LabelFrame(self, text="Registro de Mascotas")
        frame_registro.pack(fill="x", padx=10, pady=10)

        # Nombre
        ttk.Label(frame_registro, text="Nombre:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.entry_nombre = ttk.Entry(frame_registro, width=30)
        self.entry_nombre.grid(row=0, column=1, padx=5, pady=5)

        # Especie
        ttk.Label(frame_registro, text="Especie:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.entry_especie = ttk.Entry(frame_registro, width=30)
        self.entry_especie.grid(row=1, column=1, padx=5, pady=5)

        # Raza
        ttk.Label(frame_registro, text="Raza:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.entry_raza = ttk.Entry(frame_registro, width=30)
        self.entry_raza.grid(row=2, column=1, padx=5, pady=5)

        # Color
        ttk.Label(frame_registro, text="Color:").grid(row=3, column=0, padx=5, pady=5, sticky="w")
        self.entry_color = ttk.Entry(frame_registro, width=30)
        self.entry_color.grid(row=3, column=1, padx=5, pady=5)

        # Tamaño
        ttk.Label(frame_registro, text="Tamaño:").grid(row=4, column=0, padx=5, pady=5, sticky="w")
        self.entry_tamano = ttk.Entry(frame_registro, width=30)
        self.entry_tamano.grid(row=4, column=1, padx=5, pady=5)

        # Año nacimiento
        ttk.Label(frame_registro, text="Año Nacimiento:").grid(row=5, column=0, padx=5, pady=5, sticky="w")
        self.entry_anio = ttk.Entry(frame_registro, width=30)
        self.entry_anio.grid(row=5, column=1, padx=5, pady=5)

        # Observaciones
        ttk.Label(frame_registro, text="Observaciones:").grid(row=6, column=0, padx=5, pady=5, sticky="w")
        self.entry_observaciones = ttk.Entry(frame_registro, width=30)
        self.entry_observaciones.grid(row=6, column=1, padx=5, pady=5)

        # Cliente (combobox)
        ttk.Label(frame_registro, text="Cliente:").grid(row=7, column=0, padx=5, pady=5, sticky="w")
        frame_consulta = ttk.LabelFrame(self, text="Consultas de Mascotas")
        frame_consulta.pack(fill="both", expand=True, padx=10, pady=10)

        ttk.Button(frame_consulta, text="Mostrar todas", command=self._mostrar_todos).grid(row=0, column=0, padx=5, pady=5)

        # Botón registrar
        ttk.Button(frame_registro, text="Registrar", command=self._registrar_mascota).grid(row=8, column=0, columnspan=2, pady=10)

        # Cliente combobox
        ttk.Label(frame_registro, text="Cliente:").grid(row=7, column=0, padx=5, pady=5, sticky="w")
        self.combo_cliente = ttk.Combobox(frame_registro, width=30, state="readonly")
        self.combo_cliente.grid(row=7, column=1, padx=5, pady=5)
        self._cargar_clientes()

        # Treeview: columnas internas (keys) y encabezados visibles
        columnas = ("id", "nombre", "especie", "raza", "color", "tamano", "anio", "observaciones", "cliente")
        self.tree = ttk.Treeview(
            frame_consulta,
            columns=columnas,
            show="headings",
            selectmode="browse"
        )

        # Encabezados legibles (Año en lugar de Anio) y ancho igual para todas
        encabezados = {
            "id": "ID",
            "nombre": "Nombre",
            "especie": "Especie",
            "raza": "Raza",
            "color": "Color",
            "tamano": "Tamaño",
            "anio": "Año",
            "observaciones": "Observaciones",
            "cliente": "Cliente"
        }

        # Ancho uniforme (ajusta a tu gusto)
        ancho = 120
        for col in columnas:
            self.tree.heading(col, text=encabezados.get(col, col.capitalize()))
            self.tree.column(col, width=ancho, anchor="center", stretch=True)

        # Scrollbar vertical
        scroll = ttk.Scrollbar(frame_consulta, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scroll.set)

        # Ubicación en grid (se integra con tu layout anterior)
        self.tree.grid(row=1, column=0, columnspan=3, sticky="nsew", padx=5, pady=5)
        # Permitir editar con doble-clic sobre una fila
        self.tree.bind("<Double-1>", lambda e: self._editar_mascota())
        scroll.grid(row=1, column=3, sticky="ns")

        frame_consulta.rowconfigure(1, weight=1)
        frame_consulta.columnconfigure(0, weight=1)

        # Botones editar/eliminar
        ttk.Button(frame_consulta, text="Editar", command=self._editar_mascota).grid(row=2, column=0, pady=5)
        ttk.Button(frame_consulta, text="Eliminar", command=self._eliminar_mascota).grid(row=2, column=1, pady=5)

        self._mostrar_todos()

    def _editar_mascota(self):
        seleccionado = self.tree.selection()
        if not seleccionado:
            messagebox.showwarning("Atención", "Seleccione una mascota para editar.")
            return

        valores = self.tree.item(seleccionado[0], "values")
        mascota_id = valores[0]

        # Ventana moderna
        edit_win = tk.Toplevel(self)
        edit_win.title("Editar Mascota")
        edit_win.configure(bg=ModernVetTheme.COLORS['card_bg'])
        edit_win.geometry("400x420")

        # Título bonito
        tk.Label(edit_win, text="✏️ Editar Mascota", font=('Segoe UI', 16, 'bold'),
                bg=ModernVetTheme.COLORS['card_bg'],
                fg=ModernVetTheme.COLORS['primary']).pack(pady=(20, 10))

        form_frame = tk.Frame(edit_win, bg=ModernVetTheme.COLORS['card_bg'])
        form_frame.pack(fill='both', expand=True, padx=30, pady=10)

        labels = ["Nombre", "Especie", "Raza", "Color", "Tamaño", "Año", "Observaciones"]
        entries = []
        for i, lbl in enumerate(labels):
            tk.Label(form_frame, text=lbl + ":", font=('Segoe UI', 10, 'bold'),
                    bg=ModernVetTheme.COLORS['card_bg'],
                    fg=ModernVetTheme.COLORS['text_primary']).grid(row=i, column=0, sticky="w", pady=8)
            e = tk.Entry(form_frame, font=('Segoe UI', 10), width=24, relief='flat', bd=3)
            e.insert(0, valores[i + 1])
            e.grid(row=i, column=1, pady=8)
            entries.append(e)

        # Cliente combobox moderno
        tk.Label(form_frame, text="Cliente:", font=('Segoe UI', 10, 'bold'),
                bg=ModernVetTheme.COLORS['card_bg'],
                fg=ModernVetTheme.COLORS['text_primary']).grid(row=len(labels), column=0, sticky="w", pady=8)
        combo_clientes_edit = ttk.Combobox(form_frame, width=24, state="readonly")
        combo_clientes_edit.grid(row=len(labels), column=1, pady=8)
        combo_clientes_edit['values'] = list(self.clientes_map.keys())
        current_cliente = valores[8] if len(valores) > 8 else ""
        combo_clientes_edit.set(current_cliente)

        def guardar_cambios():
            try:
                nuevo_nombre = entries[0].get().strip()
                nuevo_especie = entries[1].get().strip()
                nuevo_raza = entries[2].get().strip()
                nuevo_color = entries[3].get().strip()
                nuevo_tamano = entries[4].get().strip()
                nuevo_anio_val = entries[5].get().strip()
                nuevo_anio = int(nuevo_anio_val) if nuevo_anio_val.isdigit() else None
                nuevo_obs = entries[6].get().strip()
                nuevo_cliente_nombre = combo_clientes_edit.get()
                nuevo_cliente_id = self.clientes_map.get(nuevo_cliente_nombre)

                if not nuevo_nombre:
                    messagebox.showerror("Error", "El nombre es obligatorio.")
                    return
                if not nuevo_especie:
                    messagebox.showerror("Error", "La especie es obligatoria.")
                    return
                if not nuevo_cliente_id:
                    messagebox.showerror("Error", "Debe seleccionar un cliente válido.")
                    return

                # llamar al manager (se asume que existe actualizar)
                self.manager.actualizar(
                    mascota_id,
                    nuevo_nombre,
                    nuevo_especie,
                    nuevo_raza,
                    nuevo_color,
                    nuevo_tamano,
                    nuevo_anio,
                    nuevo_obs,
                    nuevo_cliente_id
                )
                messagebox.showinfo("Éxito", "Mascota actualizada.")
                edit_win.destroy()
                self._cargar_clientes()
                self._mostrar_todos()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        # Botón guardar bonito
            ttk.Button(edit_win, text="💾 Guardar", font=('Segoe UI', 11, 'bold'),
            bg=ModernVetTheme.COLORS['primary'],
            fg='white', relief='flat', padx=30, pady=10,
            command=guardar_cambios).pack(pady=20)

    # ----- Cargar clientes en combobox -----
    def _cargar_clientes(self):
        clientes = self.db.ejecutar("SELECT id, nombre, apellido FROM clientes ORDER BY nombre, apellido").fetchall()
        # mapa "Nombre Apellido" -> id
        self.clientes_map = {f"{c[1]} {c[2]}": c[0] for c in clientes}
        self.combo_cliente["values"] = list(self.clientes_map.keys())

    # ----- Refrescar clientes -----
    def refrescar_clientes(self):
        """Vuelve a cargar los clientes en el combobox."""
        self._cargar_clientes()

    # ----- Registrar mascota -----
    def _registrar_mascota(self):
        try:
            cliente_nombre = self.combo_cliente.get()
            cliente_id = self.clientes_map.get(cliente_nombre)
            if not cliente_id:
                messagebox.showerror("Error", "Debe seleccionar un cliente válido.")
                return

            # validaciones sencillas
            nombre = self.entry_nombre.get().strip()
            especie = self.entry_especie.get().strip()
            raza = self.entry_raza.get().strip()
            color = self.entry_color.get().strip()
            tamano = self.entry_tamano.get().strip()
            anio_val = self.entry_anio.get().strip()
            anio = int(anio_val) if anio_val.isdigit() else None
            observaciones = self.entry_observaciones.get().strip()

            if not nombre:
                messagebox.showerror("Error", "El nombre de la mascota es obligatorio.")
                return
            if not especie:
                messagebox.showerror("Error", "La especie es obligatoria.")
                return

            m = Mascota(
                nombre=nombre,
                especie=especie,
                raza=raza,
                color=color,
                tamano=tamano,
                anio_nacimiento=anio,
                observaciones=observaciones,
                cliente_id=cliente_id
            )
            self.manager.registrar(m)
            messagebox.showinfo("Éxito", "Mascota registrada correctamente.")
            # refrescar lista y limpiar formulario
            self._mostrar_todos()
            self._limpiar_formulario()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _limpiar_formulario(self):
        self.entry_nombre.delete(0, tk.END)
        self.entry_especie.delete(0, tk.END)
        self.entry_raza.delete(0, tk.END)
        self.entry_color.delete(0, tk.END)
        self.entry_tamano.delete(0, tk.END)
        self.entry_anio.delete(0, tk.END)
        self.entry_observaciones.delete(0, tk.END)
        self.combo_cliente.set("")

    # ----- Mostrar todas -----
    def _mostrar_todos(self):
        try:
            mascotas = self.manager.obtener_todas()
        except Exception:
            # si el manager devuelve distinto formato, intenta recuperar sin join
            mascotas = self.manager.listar_por_cliente(-1) if hasattr(self.manager, "listar_por_cliente") else []

        self._llenar_tabla(mascotas)

    def _llenar_tabla(self, mascotas):
        # limpiar
        for row in self.tree.get_children():
            self.tree.delete(row)

        # insertar: se asume que cada m tiene 9 columnas:
        # (id, nombre, especie, raza, color, tamano, anio_nacimiento, observaciones, cliente)
        for m in mascotas:
            # asegurar la longitud y formatear año en caso de None
            try:
                id_, nombre, especie, raza, color, tamano, anio, obs, cliente = m
            except Exception:
                # si la tupla tiene otro formato, inserta todo tal cual
                self.tree.insert("", "end", values=m)
                continue

            anio_display = anio if (anio is not None and str(anio).strip() != "") else ""
            cliente_display = cliente if cliente is not None else ""
            self.tree.insert("", "end", values=(id_, nombre, especie, raza, color, tamano, anio_display, obs, cliente_display))

    

    def actualizar(self, mascota_id: int, nombre: str, especie: str, raza: str,
               color: str, tamano: str, anio_nacimiento: int | None,
               observaciones: str, cliente_id: int):
        """
        Actualiza la mascota con id = mascota_id.
        """
        # validaciones básicas
        if not isinstance(mascota_id, int):
            raise ValueError("ID de mascota inválido.")
        if not nombre or not especie:
            raise ValueError("Nombre y especie son obligatorios.")
        # actualizar en DB
        sql = """
        UPDATE mascotas
        SET nombre = ?, especie = ?, raza = ?, color = ?, tamano = ?,
        anio_nacimiento = ?, observaciones = ?, cliente_id = ?
        WHERE id = ?
        """
        self.db.ejecutar(sql, (nombre.strip(), especie.strip(), raza.strip(), color.strip(),
                           tamano.strip(), anio_nacimiento, observaciones.strip(), cliente_id, mascota_id))


    # ----- Eliminar -----
    def _eliminar_mascota(self):
        seleccionado = self.tree.selection()
        if not seleccionado:
            messagebox.showwarning("Atención", "Seleccione una mascota para eliminar.")
            return

        mascota_id = self.tree.item(seleccionado[0], "values")[0]
        confirm = messagebox.askyesno("Confirmar", f"¿Eliminar mascota ID {mascota_id}?")
        if confirm:
            self.manager.eliminar(mascota_id)
            messagebox.showinfo("Éxito", "Mascota eliminada.")
            self._mostrar_todos()