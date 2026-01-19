import tkinter as tk
from tkinter import ttk, messagebox
from models.historial import HistorialClinico
from managers.historial_manager import HistorialManager
from modules.theme import ModernVetTheme


class HistorialUI(tk.Frame):
    def __init__(self, parent, db, auth):
        super().__init__(parent, bg=ModernVetTheme.COLORS['background'])
        self.manager = HistorialManager(db)
        self.db = db
        self.auth = auth
        self._build_ui()
        try:
            self.winfo_toplevel().bind("<<MascotasActualizadas>>", lambda e: (self._cargar_mascotas(), self._cargar_mascotas_buscar()))
        except Exception:
            # en caso de que todavía no exista el toplevel, reintentamos al mostrar
            pass
        self._cargar_mascotas()
        self._cargar_mascotas_buscar()

    def _build_ui(self):
        main = tk.Frame(self, bg=ModernVetTheme.COLORS['background'])
        main.pack(fill='both', expand=True, padx=20, pady=20)

        # Header
        header = tk.Frame(main, bg=ModernVetTheme.COLORS['background'])
        header.pack(fill='x', pady=(0, 10))
        tk.Label(header, text="📋 Historial Clínico",
                 font=('Segoe UI', 18, 'bold'),
                 bg=ModernVetTheme.COLORS['background'],
                 fg=ModernVetTheme.COLORS['text_primary']).pack(side='left')

        # Buttons (acciones rápidas)
        actions = tk.Frame(header, bg=ModernVetTheme.COLORS['background'])
        actions.pack(side='right')
        tk.Button(actions, text="🔄 Refrescar", font=('Segoe UI', 10),
                  bg=ModernVetTheme.COLORS['card_bg'],
                  fg=ModernVetTheme.COLORS['text_primary'],
                  relief='solid', bd=1, padx=12, pady=8,
                  command=self._cargar_mascotas_buscar).pack(side='right', padx=(6,0))
        tk.Button(actions, text="➕ Nueva Consulta", font=('Segoe UI', 10, 'bold'),
                  bg=ModernVetTheme.COLORS['primary'], fg='white',
                  relief='flat', padx=12, pady=8,
                  command=lambda: self._focus_registro()).pack(side='right', padx=6)

        # --- Registro: tarjeta limpia ---
        registro_card = tk.Frame(main, bg=ModernVetTheme.COLORS['card_bg'], bd=0, relief='flat')
        registro_card.pack(fill='x', pady=(0, 12))
        registro_card_inner = tk.Frame(registro_card, bg=ModernVetTheme.COLORS['card_bg'])
        registro_card_inner.pack(fill='both', padx=16, pady=12)

        tk.Label(registro_card_inner, text="Registrar Consulta",
                 font=('Segoe UI', 12, 'bold'),
                 bg=ModernVetTheme.COLORS['card_bg'],
                 fg=ModernVetTheme.COLORS['text_primary']).grid(row=0, column=0, columnspan=3, sticky='w', pady=(0,8))

        tk.Label(registro_card_inner, text="Mascota:", bg=ModernVetTheme.COLORS['card_bg']).grid(row=1, column=0, sticky='e', padx=6, pady=6)
        self.cb_mascota = ttk.Combobox(registro_card_inner, width=50, state="readonly")
        self.cb_mascota.grid(row=1, column=1, columnspan=2, sticky='w', padx=6, pady=6)
        self._cargar_mascotas()

        tk.Label(registro_card_inner, text="Motivo:", bg=ModernVetTheme.COLORS['card_bg']).grid(row=2, column=0, sticky='e', padx=6, pady=6)
        self.e_motivo = ttk.Entry(registro_card_inner, width=60)
        self.e_motivo.grid(row=2, column=1, columnspan=2, sticky='w', padx=6, pady=6)

        tk.Label(registro_card_inner, text="Diagnóstico:", bg=ModernVetTheme.COLORS['card_bg']).grid(row=3, column=0, sticky='e', padx=6, pady=6)
        self.e_diag = ttk.Entry(registro_card_inner, width=60)
        self.e_diag.grid(row=3, column=1, columnspan=2, sticky='w', padx=6, pady=6)

        tk.Label(registro_card_inner, text="Tratamiento:", bg=ModernVetTheme.COLORS['card_bg']).grid(row=4, column=0, sticky='e', padx=6, pady=6)
        self.e_trat = ttk.Entry(registro_card_inner, width=60)
        self.e_trat.grid(row=4, column=1, columnspan=2, sticky='w', padx=6, pady=6)

        tk.Label(registro_card_inner, text="Observaciones:", bg=ModernVetTheme.COLORS['card_bg']).grid(row=5, column=0, sticky='ne', padx=6, pady=6)
        self.e_obs = tk.Text(registro_card_inner, height=4, width=60, bd=1, relief='solid')
        self.e_obs.grid(row=5, column=1, columnspan=2, sticky='w', padx=6, pady=6)

        btn_reg = tk.Button(registro_card_inner, text="✅ Registrar Consulta",
                            bg=ModernVetTheme.COLORS['primary'], fg='white',
                            font=('Segoe UI', 10, 'bold'), relief='flat',
                            command=self._agregar)
        btn_reg.grid(row=6, column=2, sticky='e', padx=6, pady=(8,0))

        # --- Ver Historial: tarjeta con tabla ---
        ver_card = tk.Frame(main, bg=ModernVetTheme.COLORS['card_bg'], bd=0, relief='flat')
        ver_card.pack(fill='both', expand=True)

        ver_top = tk.Frame(ver_card, bg=ModernVetTheme.COLORS['card_bg'])
        ver_top.pack(fill='x', padx=16, pady=(12,6))

        tk.Label(ver_top, text="Ver Historial", font=('Segoe UI', 12, 'bold'),
                 bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['text_primary']).pack(side='left')

        filtro_frame = tk.Frame(ver_top, bg=ModernVetTheme.COLORS['card_bg'])
        filtro_frame.pack(side='right')

        tk.Label(filtro_frame, text="Mascota:", bg=ModernVetTheme.COLORS['card_bg']).pack(side='left', padx=(0,6))
        self.cb_buscar_mascota = ttk.Combobox(filtro_frame, width=40, state="readonly")
        self.cb_buscar_mascota.pack(side='left', padx=(0,6))
        self._cargar_mascotas_buscar()
        # Cuando el usuario cambie la selección, cargar el historial automáticamente
        self.cb_buscar_mascota.bind("<<ComboboxSelected>>", lambda e: self._ver())

        tk.Button(filtro_frame, text="🔎 Ver", bg=ModernVetTheme.COLORS['primary'], fg='white',
                  relief='flat', command=self._ver).pack(side='left')

        # Treeview con scrollbar
        table_frame = tk.Frame(ver_card, bg=ModernVetTheme.COLORS['card_bg'])
        table_frame.pack(fill='both', expand=True, padx=12, pady=(0,12))

        cols = ("fecha", "motivo", "diagnostico", "tratamiento", "observaciones")
        cols = ("id", "fecha", "motivo", "diagnostico", "tratamiento", "observaciones")
        self.tv = ttk.Treeview(table_frame, columns=cols, show='headings', style='Modern.Treeview')
        headings = [
            ("id", "ID", 60),
            ("fecha", "Fecha", 160),
            ("motivo", "Motivo", 200),
            ("diagnostico", "Diagnóstico", 220),
            ("tratamiento", "Tratamiento", 220),
            ("observaciones", "Observaciones", 260),
        ]
        for key, title, w in headings:
            self.tv.heading(key, text=title)
            self.tv.column(key, width=w, anchor='w')

        yscroll = ttk.Scrollbar(table_frame, orient='vertical', command=self.tv.yview)
        xscroll = ttk.Scrollbar(table_frame, orient='horizontal', command=self.tv.xview)
        self.tv.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

        self.tv.pack(side='left', fill='both', expand=True)
        yscroll.pack(side='right', fill='y')
        xscroll.pack(side='bottom', fill='x')

        # acciones debajo de la tabla (coherentes con diseño)
        actions_row = tk.Frame(ver_card, bg=ModernVetTheme.COLORS['card_bg'])
        actions_row.pack(fill='x', padx=12, pady=(6,12))

        tk.Button(actions_row, text="🖨️ Exportar", command=self._exportar_seleccion).pack(side='left', padx=6)
        tk.Button(actions_row, text="✏️ Editar", bg=ModernVetTheme.COLORS['card_bg'],
            fg=ModernVetTheme.COLORS['text_primary'], relief='solid', bd=1,
            command=self._editar_seleccion).pack(side='left', padx=6)
        tk.Button(actions_row, text="🗑️ Eliminar", bg=ModernVetTheme.COLORS['danger'],
            fg='white', relief='flat', command=self._eliminar_seleccion).pack(side='left', padx=6)



    # helpers / DB load
    def _cargar_mascotas(self):
        rows = self.db.ejecutar("""
            SELECT m.id, m.nombre, c.nombre, c.apellido
            FROM mascotas m
            JOIN clientes c ON m.cliente_id = c.id
            ORDER BY m.nombre
        """).fetchall()
        values = [f"{r[0]} - {r[1]} (Dueño: {r[2]} {r[3]})" for r in rows]
        self.cb_mascota["values"] = values
        if values:
            try:
                self.cb_mascota.current(0)
            except Exception:
                pass
        else:
            self.cb_mascota.set('')


    def _cargar_mascotas_buscar(self):
        rows = self.db.ejecutar("""
            SELECT m.id, m.nombre, c.nombre, c.apellido
            FROM mascotas m
            JOIN clientes c ON m.cliente_id = c.id
            ORDER BY m.nombre
        """).fetchall()
        values = [f"{r[0]} - {r[1]} (Dueño: {r[2]} {r[3]})" for r in rows]
        self.cb_buscar_mascota["values"] = values

        if values:
            try:
                self.cb_buscar_mascota.current(0)
                # cargar historial para la primera mascota
                self._ver()
            except Exception:
                pass
        else:
            self.cb_buscar_mascota.set('')


    def _focus_registro(self):
        self.cb_mascota.focus_set()

    def _agregar(self):
        if not self.auth.has_permission("veterinario"):
            messagebox.showerror("Acceso", "Se requiere rol de veterinario.")
            return
        if not self.cb_mascota.get():
            messagebox.showerror("Validación", "Debe seleccionar una mascota.")
            return

        mid = int(self.cb_mascota.get().split(" - ")[0])
        h = HistorialClinico(
            mascota_id=mid,
            veterinario_id=self.auth.session_user.get("id"),
            motivo=self.e_motivo.get().strip(),
            diagnostico=self.e_diag.get().strip(),
            tratamiento=self.e_trat.get().strip(),
            observaciones=self.e_obs.get("1.0", "end").strip()
        )
        new_id = self.manager.agregar(h)
        if new_id:
            messagebox.showinfo("Éxito", "Consulta registrada.")
            # limpiar formulario
            try:
                self.e_motivo.delete(0, "end")
                self.e_diag.delete(0, "end")
                self.e_trat.delete(0, "end")
                self.e_obs.delete("1.0", "end")
            except Exception:
                pass
            # recargar combobox y tabla para la mascota actual
            self._cargar_mascotas_buscar()
            # asegurar que la mascota actual esté seleccionada en cb_buscar_mascota
            try:
                cur_masc = self.cb_mascota.get()
                if cur_masc and cur_masc in self.cb_buscar_mascota["values"]:
                    idx = self.cb_buscar_mascota["values"].index(cur_masc)
                    self.cb_buscar_mascota.current(idx)
            except Exception:
                pass
            self._ver()
        else:
            messagebox.showwarning("Aviso", "No se pudo registrar la consulta.")


    def _ver(self):
        # limpiar tabla
        for i in self.tv.get_children():
            self.tv.delete(i)

        sel_text = self.cb_buscar_mascota.get().strip()
        if not sel_text:
            # no mostrar error si no hay selección al iniciar
            return

        try:
            mid = int(sel_text.split(" - ")[0])
        except Exception:
            messagebox.showerror("Error", "Formato de mascota inválido.")
            return

        try:
            rows = self.manager.obtener(mid)  # devuelve (id, fecha, motivo, diag, trat, obs)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar el historial: {e}")
            return

        rows = list(rows)
        if not rows:
            # tabla queda vacía si no hay consultas
            return

        for r in rows:
            # r = (id, fecha_consulta, motivo, diagnostico, tratamiento, observaciones)
            registro_id, fecha, motivo, diag, trat, obs = r
            self.tv.insert("", "end", values=(registro_id, fecha, motivo, diag, trat, obs))

        # seleccionar la primera fila visible
        first = self.tv.get_children()[0]
        self.tv.selection_set(first)
        self.tv.focus(first)
        self.tv.see(first)
        self.tv.focus_set()

        # bind double click para detalle
        self.tv.bind("<Double-1>", lambda e: self._mostrar_detalle())

    def _mostrar_detalle(self):
        """Muestra un pequeño popup con los datos de la fila seleccionada."""
        sel = self.tv.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione una fila para ver detalles.")
            return
        vals = self.tv.item(sel[0], "values")
        # Construir texto legible
        texto = (
            f"Fecha: {vals[0]}\n"
            f"Motivo: {vals[1]}\n"
            f"Diagnóstico: {vals[2]}\n"
            f"Tratamiento: {vals[3]}\n"
            f"Observaciones: {vals[4]}\n"
        )
        # Ventana modal simple
        win = tk.Toplevel(self)
        win.title("Detalle de Consulta")
        win.geometry("600x320")
        win.transient(self.winfo_toplevel())
        win.grab_set()
        tk.Label(win, text="Detalle de Consulta", font=('Segoe UI', 14, 'bold')).pack(pady=(10,6))
        txt = tk.Text(win, wrap='word', height=12)
        txt.pack(fill='both', expand=True, padx=12, pady=8)
        txt.insert('1.0', texto)
        txt.config(state='disabled')
        tk.Button(win, text="Cerrar", command=win.destroy).pack(pady=(0,12))

    def _editar_seleccion(self):
        sel = self.tv.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione una fila para editar.")
            return
        vals = self.tv.item(sel[0], "values")
        registro_id = vals[0]
        fecha = vals[1]
        motivo = vals[2]
        diag = vals[3]
        trat = vals[4]
        obs = vals[5]

        win = tk.Toplevel(self)
        win.title("✏️ Editar Consulta")
        win.geometry("760x420")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        tk.Label(win, text=f"Fecha: {fecha}", font=('Segoe UI', 10)).pack(anchor='w', padx=12, pady=(8,0))

        frm = tk.Frame(win)
        frm.pack(fill='both', expand=True, padx=12, pady=8)

        tk.Label(frm, text="Motivo:", font=('Segoe UI', 10, 'bold')).grid(row=0, column=0, sticky='w')
        e_mot = tk.Entry(frm, width=90); e_mot.grid(row=0, column=1, pady=4); e_mot.insert(0, motivo)

        tk.Label(frm, text="Diagnóstico:", font=('Segoe UI', 10, 'bold')).grid(row=1, column=0, sticky='w')
        e_diag = tk.Entry(frm, width=90); e_diag.grid(row=1, column=1, pady=4); e_diag.insert(0, diag)

        tk.Label(frm, text="Tratamiento:", font=('Segoe UI', 10, 'bold')).grid(row=2, column=0, sticky='w')
        e_trat = tk.Entry(frm, width=90); e_trat.grid(row=2, column=1, pady=4); e_trat.insert(0, trat)

        tk.Label(frm, text="Observaciones:", font=('Segoe UI', 10, 'bold')).grid(row=3, column=0, sticky='nw')
        t_obs = tk.Text(frm, height=6, width=68); t_obs.grid(row=3, column=1, pady=4); t_obs.insert('1.0', obs)

        def guardar_edits():
            nuevo_mot = e_mot.get().strip()
            nuevo_diag = e_diag.get().strip()
            nuevo_trat = e_trat.get().strip()
            nuevo_obs = t_obs.get("1.0", "end").strip()
            try:
                cnt = self.manager.actualizar_por_id(registro_id, nuevo_mot, nuevo_diag, nuevo_trat, nuevo_obs)
                if cnt:
                    messagebox.showinfo("Éxito", "Consulta actualizada.")
                    win.destroy()
                    self._cargar_mascotas_buscar()
                    self._ver()
                else:
                    messagebox.showwarning("Aviso", "No se actualizaron cambios.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

        tk.Button(win, text="💾 Guardar", bg=ModernVetTheme.COLORS['primary'], fg='white',
                command=guardar_edits).pack(pady=(4,10))


    def _eliminar_seleccion(self):
        sel = self.tv.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione una fila para eliminar.")
            return
        vals = self.tv.item(sel[0], "values")
        registro_id = vals[0]
        if not messagebox.askyesno("Confirmar", "Eliminar la consulta seleccionada?"):
            return
        try:
            cnt = self.manager.eliminar_por_id(registro_id)
            if cnt:
                messagebox.showinfo("Éxito", "Consulta eliminada.")
                self._cargar_mascotas_buscar()
                self._ver()
            else:
                messagebox.showwarning("Aviso", "No se eliminó (verifique).")
        except Exception as e:
            messagebox.showerror("Error", str(e))


    def _exportar_seleccion(self):
        sel = self.tv.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione una fila para exportar.")
            return
        row = self.tv.item(sel[0], "values")
        messagebox.showinfo("Exportar", f"Exportar: {row}")

