# modules/clientes.py
import tkinter as tk
from tkinter import ttk, messagebox
from models.cliente import Cliente
from managers.cliente_manager import ClienteManager
import re
import sys
import os
from modules.theme import ModernVetTheme
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

class ClientesUI(ttk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.parent = parent
        self.manager = ClienteManager(self.db)
        self.setup_ui()
        self._mostrar_todos()

    def setup_ui(self):
        self.configure(style='Card.TFrame')

        # Header
        header_frame = tk.Frame(self, bg=ModernVetTheme.COLORS['background'])
        header_frame.pack(fill='x', padx=20, pady=(20, 0))

        tk.Label(header_frame, text="👥 Gestión de Clientes",
                font=('Segoe UI', 20, 'bold'),
                bg=ModernVetTheme.COLORS['background'],
                fg=ModernVetTheme.COLORS['text_primary']).pack(side='left')

        nuevo_btn = tk.Button(header_frame,
            text="➕ Nuevo Cliente",
            font=('Segoe UI', 10, 'bold'),
            bg=ModernVetTheme.COLORS['primary'],
            fg='white',
            relief='flat',
            padx=20,
            pady=10,
            cursor='hand2',
            command=self.abrir_formulario_nuevo_cliente)
        nuevo_btn.pack(side='right', padx=(10, 0))

        # Main card
        frame_consulta = tk.Frame(self, bg=ModernVetTheme.COLORS['card_bg'])
        frame_consulta.pack(fill="both", expand=True, padx=20, pady=20)

        # Treeview + scrollbar
        v_scrollbar = ttk.Scrollbar(frame_consulta)
        v_scrollbar.pack(side='right', fill='y')

        columnas = ("ID", "Nombre", "Apellido", "Teléfono", "Email", "Dirección")
        encabezados = [
            "ID", "👤 Nombre", "👤 Apellido", "📞 Teléfono", "✉️ Email", "🏠 Dirección"
        ]
        self.tree = ttk.Treeview(
            frame_consulta,
            columns=columnas,
            show="headings",
            yscrollcommand=v_scrollbar.set,
            style='Modern.Treeview'
        )
        for col, txt in zip(columnas, encabezados):
            self.tree.heading(col, text=txt)
            self.tree.column(col, width=140 if col != "ID" else 80, anchor="center", stretch=True)

        self.tree.pack(fill='both', expand=True, padx=12, pady=12)
        v_scrollbar.config(command=self.tree.yview)

        # Buttons row
        btn_frame = tk.Frame(frame_consulta, bg=ModernVetTheme.COLORS['card_bg'])
        btn_frame.pack(fill='x', padx=12, pady=(0,10))

        tk.Button(btn_frame, text="✏️ Editar", font=('Segoe UI', 10, 'bold'),
                bg=ModernVetTheme.COLORS['primary'],
                fg='white', relief='flat', padx=18, pady=8,
                cursor='hand2', command=self._editar_cliente).pack(side='left', padx=(0, 8))

        tk.Button(btn_frame, text="🗑️ Eliminar", font=('Segoe UI', 10, 'bold'),
                bg=ModernVetTheme.COLORS['danger'],
                fg='white', relief='flat', padx=18, pady=8,
                cursor='hand2', command=self._eliminar_cliente).pack(side='left')

        # Double-click edit
        self.tree.bind("<Double-1>", lambda e: self._editar_cliente())

    # ---------- CRUD y UI modals ----------
    def abrir_formulario_nuevo_cliente(self):
        win = tk.Toplevel(self)
        win.title("Nuevo Cliente")
        win.configure(bg=ModernVetTheme.COLORS['card_bg'])
        win.geometry("420x360")
        win.transient(self)
        win.grab_set()

        tk.Label(win, text="➕ Registrar Cliente", font=('Segoe UI', 16, 'bold'),
                bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['primary']).pack(pady=(18,8))

        form = tk.Frame(win, bg=ModernVetTheme.COLORS['card_bg'])
        form.pack(fill='both', expand=True, padx=20, pady=10)

        labels = ["Nombre", "Apellido", "Teléfono", "Email", "Dirección"]
        entries = {}
        for i, lbl in enumerate(labels):
            tk.Label(form, text=lbl + ":", font=('Segoe UI', 10, 'bold'),
                    bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['text_primary'])\
                .grid(row=i, column=0, sticky='w', pady=8)
            e = tk.Entry(form, font=('Segoe UI', 10), width=30, relief='flat', bd=3)
            e.grid(row=i, column=1, pady=8, padx=(8,0))
            entries[lbl] = e

        def guardar():
            try:
                nombre = entries["Nombre"].get().strip()
                apellido = entries["Apellido"].get().strip()
                telefono = entries["Teléfono"].get().strip()
                email = entries["Email"].get().strip()
                direccion = entries["Dirección"].get().strip()

                # validaciones sencillas (delegar a manager si lo prefieres)
                if not nombre or not apellido:
                    raise ValueError("Nombre y apellido son obligatorios.")

                cliente = Cliente(nombre, apellido, telefono, email, direccion)
                cliente_id = self.manager.registrar_cliente(cliente)
                if not cliente_id:
                    raise Exception("No se pudo registrar el cliente.")

                messagebox.showinfo("Éxito", f"Cliente registrado con ID {cliente_id}")
                win.destroy()
                self._mostrar_todos()
                try:
                    self.winfo_toplevel().event_generate("<<ClientesActualizados>>", when="tail")
                except Exception:
                    pass
            except Exception as e:
                messagebox.showerror("Error", str(e))

        tk.Button(win, text="💾 Registrar", font=('Segoe UI', 11, 'bold'),
                  bg=ModernVetTheme.COLORS['primary'], fg='white', relief='flat',
                  padx=30, pady=10, command=guardar).pack(pady=12)

    def _mostrar_todos(self):
        try:
            resultados = self.manager.obtener_todos()
        except Exception:
            resultados = []
        self._llenar_tabla(resultados)

    def _llenar_tabla(self, clientes):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for cliente in clientes:
            # cliente esperado: (id, nombre, apellido, telefono, email, direccion)
            self.tree.insert("", "end", values=(cliente[0], cliente[1], cliente[2], cliente[3] or "", cliente[4] or "", cliente[5] or ""))

    def _editar_cliente(self):
        seleccionado = self.tree.selection()
        if not seleccionado:
            messagebox.showwarning("Atención", "Seleccione un cliente para editar.")
            return

        valores = self.tree.item(seleccionado[0], "values")
        cliente_id = valores[0]

        edit_win = tk.Toplevel(self)
        edit_win.title("Editar Cliente")
        edit_win.configure(bg=ModernVetTheme.COLORS['card_bg'])
        edit_win.geometry("420x350")
        edit_win.transient(self)
        edit_win.grab_set()

        tk.Label(edit_win, text="✏️ Editar Cliente", font=('Segoe UI', 16, 'bold'),
                bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['primary']).pack(pady=(18,8))

        form = tk.Frame(edit_win, bg=ModernVetTheme.COLORS['card_bg'])
        form.pack(fill='both', expand=True, padx=20, pady=10)

        campos = ["Nombre", "Apellido", "Teléfono", "Email", "Dirección"]
        entries = {}
        for i, campo in enumerate(campos):
            tk.Label(form, text=campo + ":", font=('Segoe UI', 10, 'bold'),
                    bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['text_primary']).grid(row=i, column=0, sticky="w", pady=8)
            e = tk.Entry(form, font=('Segoe UI', 10), width=30, relief='flat', bd=3)
            e.insert(0, valores[i + 1])
            e.grid(row=i, column=1, pady=8, padx=(8,0))
            entries[campo] = e

        def guardar_cambios():
            try:
                nombre = entries["Nombre"].get().strip()
                apellido = entries["Apellido"].get().strip()
                telefono = entries["Teléfono"].get().strip()
                email = entries["Email"].get().strip()
                direccion = entries["Dirección"].get().strip()

                if not nombre or not apellido:
                    raise ValueError("Nombre y apellido son obligatorios.")

                cliente = Cliente(nombre, apellido, telefono, email, direccion)
                self.manager.actualizar_cliente(cliente, cliente_id)
                messagebox.showinfo("Éxito", "Cliente actualizado correctamente.")
                edit_win.destroy()
                self._mostrar_todos()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        tk.Button(edit_win, text="💾 Guardar", font=('Segoe UI', 11, 'bold'),
                  bg=ModernVetTheme.COLORS['primary'], fg='white', relief='flat',
                  padx=30, pady=10, command=guardar_cambios).pack(pady=12)

    def _eliminar_cliente(self):
        seleccionado = self.tree.selection()
        if not seleccionado:
            messagebox.showwarning("Atención", "Seleccione un cliente para eliminar.")
            return

        valores = self.tree.item(seleccionado[0], "values")
        cliente_id = valores[0]

        confirm = messagebox.askyesno("Confirmar", f"¿Eliminar cliente ID {cliente_id}?")
        if confirm:
            self.manager.eliminar_cliente(cliente_id)
            messagebox.showinfo("Éxito", "Cliente eliminado correctamente.")
            self._mostrar_todos()
