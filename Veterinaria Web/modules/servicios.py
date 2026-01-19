import tkinter as tk
from tkinter import ttk, messagebox
from modules.theme import ModernVetTheme
from managers.servicio_manager import Servicio, ServicioManager


class ServiciosUI(tk.Frame):
    def __init__(self, parent, db, manager):
        super().__init__(parent, bg=ModernVetTheme.COLORS["background"])
        self.db = db
        self.manager = manager

        # Estado de ordenamiento: column -> ("asc"|"desc")
        self._sort_state = {"ID": "asc"}

        self._build_ui()
        self._cargar_servicios()  # carga inicial

    def _build_ui(self):
        # Header y acciones (estilo parecido a MascotasUI)
        header_frame = tk.Frame(self, bg=ModernVetTheme.COLORS["background"])
        header_frame.pack(fill="x", padx=20, pady=(10, 6))

        title = tk.Label(header_frame, text="🛠️ Gestión de Servicios",
                         font=("Segoe UI", 18, "bold"),
                         bg=ModernVetTheme.COLORS["background"],
                         fg=ModernVetTheme.COLORS["text_primary"])
        title.pack(side="left")

        actions = tk.Frame(header_frame, bg=ModernVetTheme.COLORS["background"])
        actions.pack(side="right")

        tk.Button(actions, text="➕ Nuevo servicio",
                  font=('Segoe UI', 10, 'bold'),
                  bg=ModernVetTheme.COLORS['primary'],
                  fg='white', relief='flat', padx=14, pady=8,
                  cursor='hand2', command=self._nuevo_servicio).pack(side='right', padx=(10, 0))

        tk.Button(actions, text="🗑 Eliminar seleccionado",
                  font=('Segoe UI', 10),
                  bg=ModernVetTheme.COLORS['danger'],
                  fg='white', relief='flat', padx=14, pady=8,
                  cursor='hand2', command=self._eliminar_servicio).pack(side='right')

        # Búsqueda
        search_frame = tk.Frame(self, bg=ModernVetTheme.COLORS["card_bg"], padx=12, pady=10)
        search_frame.pack(fill="x", padx=20, pady=(0, 10))

        tk.Label(search_frame, text="🔎 Buscar:", bg=ModernVetTheme.COLORS["card_bg"],
                 fg=ModernVetTheme.COLORS["text_primary"]).pack(side="left")
        self.search_var = tk.StringVar()
        entry_search = ttk.Entry(search_frame, textvariable=self.search_var, width=36)
        entry_search.pack(side="left", padx=(8, 6))
        entry_search.bind("<Return>", lambda e: self._cargar_servicios())

        ttk.Button(search_frame, text="Buscar", command=self._cargar_servicios).pack(side="left", padx=(6, 8))
        ttk.Button(search_frame, text="Mostrar todos", command=lambda: (self.search_var.set(""), self._cargar_servicios())).pack(side="left")

        # Tabla con scrollbars
        list_frame = tk.Frame(self, bg=ModernVetTheme.COLORS["card_bg"])
        list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        v_scroll = ttk.Scrollbar(list_frame, orient="vertical")
        v_scroll.pack(side="right", fill="y")
        h_scroll = ttk.Scrollbar(list_frame, orient="horizontal")
        h_scroll.pack(side="bottom", fill="x")

        columns = ("ID", "Nombre", "Categoría", "Precio")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings",
                                 yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set,
                                 selectmode="extended", style="Modern.Treeview")

        # Encabezados con click para ordenar
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self._ordenar_por(c))
            # ajustar ancho
            if col == "ID":
                self.tree.column(col, width=60, anchor="center")
            elif col == "Precio":
                self.tree.column(col, width=120, anchor="e")
            else:
                self.tree.column(col, width=220, anchor="w")

        self.tree.pack(fill="both", expand=True)
        v_scroll.config(command=self.tree.yview)
        h_scroll.config(command=self.tree.xview)

        # Doble click para editar (si quieres implementar luego)
        self.tree.bind("<Double-1>", lambda e: self._editar_servicio())

    def _cargar_servicios(self):
        for iid in self.tree.get_children():
            self.tree.delete(iid)

        q = self.search_var.get().strip()
        if q:
            rows = self.db.ejecutar(
                "SELECT id, nombre, categoria, precio FROM servicios WHERE nombre LIKE ? OR categoria LIKE ?",
                (f"%{q}%", f"%{q}%")
            ).fetchall()
        else:
            rows = self.db.ejecutar("SELECT id, nombre, categoria, precio FROM servicios").fetchall()

        for r in rows:
            self.tree.insert("", "end", values=r)


    def _ordenar_por(self, column_name):
        """Alterna orden asc/desc para la columna y recarga la tabla."""
        # Si la columna ya está en sort_state, alternar; si no, establecer asc
        current = self._sort_state.get(column_name)
        if current is None:
            # limpiar otros estados y setear este
            self._sort_state.clear()
            self._sort_state[column_name] = "asc"
        else:
            # alternar
            self._sort_state[column_name] = "desc" if current == "asc" else "asc"
        self._cargar_servicios()

    def _nuevo_servicio(self):
        win = tk.Toplevel(self)
        win.title("Nuevo Servicio")
        win.geometry("360x260")
        win.transient(self)
        win.grab_set()
        win.configure(bg=ModernVetTheme.COLORS["card_bg"])

        tk.Label(win, text="➕ Nuevo Servicio", font=("Segoe UI", 14, "bold"),
                 bg=ModernVetTheme.COLORS["card_bg"], fg=ModernVetTheme.COLORS['primary']).pack(pady=(12, 6))

        frm = tk.Frame(win, bg=ModernVetTheme.COLORS["card_bg"], padx=12, pady=6)
        frm.pack(fill="both", expand=True)

        tk.Label(frm, text="Nombre:", bg=ModernVetTheme.COLORS["card_bg"]).grid(row=0, column=0, sticky="w", pady=6)
        entry_nombre = ttk.Entry(frm, width=36)
        entry_nombre.grid(row=0, column=1, pady=6)

        tk.Label(frm, text="Categoría:", bg=ModernVetTheme.COLORS["card_bg"]).grid(row=1, column=0, sticky="w", pady=6)
        entry_categoria = ttk.Entry(frm, width=36)
        entry_categoria.grid(row=1, column=1, pady=6)

        tk.Label(frm, text="Precio:", bg=ModernVetTheme.COLORS["card_bg"]).grid(row=2, column=0, sticky="w", pady=6)
        entry_precio = ttk.Entry(frm, width=36)
        entry_precio.grid(row=2, column=1, pady=6)

        def guardar():
            nombre = entry_nombre.get().strip()
            categoria = entry_categoria.get().strip()
            precio_txt = entry_precio.get().strip()

            if not nombre:
                messagebox.showerror("Error", "El nombre es obligatorio.", parent=win)
                return
            try:
                precio = float(precio_txt) if precio_txt else 0.0
            except ValueError:
                messagebox.showerror("Error", "El precio debe ser un número válido.", parent=win)
                return

            try:
                servicio = Servicio(nombre=nombre, categoria=categoria, precio=precio)
                self.manager.registrar(servicio)
                

                messagebox.showinfo("Éxito", "Servicio agregado correctamente.", parent=win)
                win.destroy()
                # recargar ordenado por ID asc para que se vea estético
                self._sort_state.clear()
                self._sort_state["ID"] = "asc"
                self._cargar_servicios()
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo crear el servicio:\n{e}", parent=win)

        btns = tk.Frame(win, bg=ModernVetTheme.COLORS["card_bg"])
        btns.pack(pady=(8, 12))
        ttk.Button(btns, text="Guardar", command=guardar).pack(side="left", padx=6)
        ttk.Button(btns, text="Cancelar", command=win.destroy).pack(side="left", padx=6)

    def _editar_servicio(self):
        """Placeholder para editar servicio al hacer doble click - opcional."""
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0], "values")
        sid = vals[0]
        # Puedes implementar edición similar a _nuevo_servicio pero cargando datos existentes.
        messagebox.showinfo("Editar", f"A implementar: editar servicio ID {sid}", parent=self)

    def _eliminar_servicio(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione al menos un servicio para eliminar.", parent=self)
            return

        # recoger ids y nombres
        ids = []
        nombres = []
        for iid in sel:
            vals = self.tree.item(iid, "values")
            try:
                ids.append(int(vals[0]))
                nombres.append(vals[1])
            except Exception:
                continue

        if not ids:
            messagebox.showerror("Error", "No se pudieron determinar los IDs seleccionados.", parent=self)
            return

        texto = "\n".join(f"- {n}" for n in nombres)
        if not messagebox.askyesno("Confirmar eliminación", f"¿Eliminar los siguientes servicios?\n\n{texto}", parent=self):
            return

        errores = []
        for sid in ids:
            try:
                self.db.ejecutar("DELETE FROM servicios WHERE id = ?", (sid,))
            except Exception as e:
                errores.append((sid, str(e)))

        if hasattr(self.db, "commit"):
            try:
                self.db.commit()
            except Exception:
                pass

        if errores:
            texto = "Algunos no pudieron eliminarse:\n" + "\n".join(f"ID {i}: {err}" for i, err in errores)
            messagebox.showerror("Error", texto, parent=self)
        else:
            messagebox.showinfo("Eliminado", "Servicio(s) eliminado(s) correctamente.", parent=self)

        # recargar con orden por ID asc
        self._sort_state.clear()
        self._sort_state["ID"] = "asc"
        self._cargar_servicios()
