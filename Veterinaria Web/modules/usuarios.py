# modules/usuarios.py
import tkinter as tk
from tkinter import ttk, messagebox
from models.usuario import Usuario
from managers.usuario_manager import UsuarioManager
from utils import hash_password
from modules.theme import ModernVetTheme

class UsuariosUI(ttk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.parent = parent
        self.manager = UsuarioManager(self.db)
        self.setup_ui()
        self._mostrar_todos()

    def setup_ui(self):
        self.configure(style='Card.TFrame')

        # Header
        header_frame = tk.Frame(self, bg=ModernVetTheme.COLORS['background'])
        header_frame.pack(fill='x', padx=20, pady=(20, 0))

        tk.Label(header_frame, text="👤 Gestión de Usuarios",
                 font=('Segoe UI', 20, 'bold'),
                 bg=ModernVetTheme.COLORS['background'],
                 fg=ModernVetTheme.COLORS['text_primary']).pack(side='left')

        nuevo_btn = tk.Button(header_frame,
            text="➕ Nuevo Usuario",
            font=('Segoe UI', 10, 'bold'),
            bg=ModernVetTheme.COLORS['primary'],
            fg='white',
            relief='flat',
            padx=20,
            pady=10,
            cursor='hand2',
            command=self.abrir_formulario_nuevo_usuario)
        nuevo_btn.pack(side='right', padx=(10, 0))

        # Main card
        frame_consulta = tk.Frame(self, bg=ModernVetTheme.COLORS['card_bg'])
        frame_consulta.pack(fill="both", expand=True, padx=20, pady=20)

        # Treeview
        v_scrollbar = ttk.Scrollbar(frame_consulta)
        v_scrollbar.pack(side='right', fill='y')

        columnas = ("ID", "Username", "Email", "Rol", "Activo")
        encabezados = ["ID", "👤 Username", "✉️ Email", "🎭 Rol", "✅ Activo"]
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
                cursor='hand2', command=self._editar_usuario).pack(side='left', padx=(0, 8))

        tk.Button(btn_frame, text="🗑️ Eliminar", font=('Segoe UI', 10, 'bold'),
                bg=ModernVetTheme.COLORS['danger'],
                fg='white', relief='flat', padx=18, pady=8,
                cursor='hand2', command=self._eliminar_usuario).pack(side='left')

        self.tree.bind("<Double-1>", lambda e: self._editar_usuario())

    # ---------- CRUD ----------
    def abrir_formulario_nuevo_usuario(self):
        win = tk.Toplevel(self)
        win.title("Nuevo Usuario")
        win.configure(bg=ModernVetTheme.COLORS['card_bg'])
        win.geometry("420x380")
        win.transient(self)
        win.grab_set()

        tk.Label(win, text="➕ Registrar Usuario", font=('Segoe UI', 16, 'bold'),
                 bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['primary']).pack(pady=(18,8))

        form = tk.Frame(win, bg=ModernVetTheme.COLORS['card_bg'])
        form.pack(fill='both', expand=True, padx=20, pady=10)

        campos = ["Username", "Email", "Contraseña", "Rol"]
        entries = {}
        for i, campo in enumerate(campos):
            tk.Label(form, text=campo + ":", font=('Segoe UI', 10, 'bold'),
                    bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['text_primary']).grid(row=i, column=0, sticky='w', pady=8)

            if campo == "Rol":
                rol_combo = ttk.Combobox(form, values=["admin", "veterinario", "recepcionista", "cliente"])
                rol_combo.grid(row=i, column=1, pady=8, padx=(8,0))
                rol_combo.current(0)
                entries[campo] = rol_combo
            else:
                e = tk.Entry(form, font=('Segoe UI', 10), width=30, relief='flat', bd=3, show="*" if campo=="Contraseña" else "")
                e.grid(row=i, column=1, pady=8, padx=(8,0))
                entries[campo] = e

        def guardar():
            try:
                username = entries["Username"].get().strip()
                email = entries["Email"].get().strip()
                password = entries["Contraseña"].get().strip()
                rol = entries["Rol"].get().strip()

                if not username or not password:
                    raise ValueError("Username y contraseña son obligatorios.")

                usuario = Usuario(
                    None, username, email, hash_password(password), rol, None, 1
                )
                self.manager.agregar(usuario)
                messagebox.showinfo("Éxito", f"Usuario {username} registrado correctamente.")
                win.destroy()
                self._mostrar_todos()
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

    def _llenar_tabla(self, usuarios):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for u in usuarios:
            self.tree.insert("", "end", values=(u.id, u.username, u.email, u.rol, "Sí" if u.activo else "No"))

    def _editar_usuario(self):
        seleccionado = self.tree.selection()
        if not seleccionado:
            messagebox.showwarning("Atención", "Seleccione un usuario para editar.")
            return

        valores = self.tree.item(seleccionado[0], "values")
        usuario_id = valores[0]

        edit_win = tk.Toplevel(self)
        edit_win.title("Editar Usuario")
        edit_win.configure(bg=ModernVetTheme.COLORS['card_bg'])
        edit_win.geometry("420x350")
        edit_win.transient(self)
        edit_win.grab_set()

        tk.Label(edit_win, text="✏️ Editar Usuario", font=('Segoe UI', 16, 'bold'),
                 bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['primary']).pack(pady=(18,8))

        form = tk.Frame(edit_win, bg=ModernVetTheme.COLORS['card_bg'])
        form.pack(fill='both', expand=True, padx=20, pady=10)

        labels = ["Username", "Email", "Rol"]
        entries = {}
        for i, lbl in enumerate(labels):
            tk.Label(form, text=lbl + ":", font=('Segoe UI', 10, 'bold'),
                    bg=ModernVetTheme.COLORS['card_bg'], fg=ModernVetTheme.COLORS['text_primary']).grid(row=i, column=0, sticky='w', pady=8)

            if lbl == "Rol":
                rol_combo = ttk.Combobox(form, values=["admin", "veterinario", "recepcionista", "cliente"])
                rol_combo.set(valores[3])
                rol_combo.grid(row=i, column=1, pady=8, padx=(8,0))
                entries[lbl] = rol_combo
            else:
                e = tk.Entry(form, font=('Segoe UI', 10), width=30, relief='flat', bd=3)
                e.insert(0, valores[i+1])
                e.grid(row=i, column=1, pady=8, padx=(8,0))
                entries[lbl] = e

        def guardar_cambios():
            try:
                username = entries["Username"].get().strip()
                email = entries["Email"].get().strip()
                rol = entries["Rol"].get().strip()

                self.manager.actualizar_usuario(usuario_id, username, email, rol)
                messagebox.showinfo("Éxito", "Usuario actualizado correctamente.")
                edit_win.destroy()
                self._mostrar_todos()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        tk.Button(edit_win, text="💾 Guardar", font=('Segoe UI', 11, 'bold'),
                  bg=ModernVetTheme.COLORS['primary'], fg='white', relief='flat',
                  padx=30, pady=10, command=guardar_cambios).pack(pady=12)

    def _eliminar_usuario(self):
        seleccionado = self.tree.selection()
        if not seleccionado:
            messagebox.showwarning("Atención", "Seleccione un usuario para eliminar.")
            return

        valores = self.tree.item(seleccionado[0], "values")
        usuario_id = valores[0]

        confirm = messagebox.askyesno("Confirmar", f"¿Eliminar usuario ID {usuario_id}?")
        if confirm:
            self.db.ejecutar("DELETE FROM usuarios WHERE id=?", (usuario_id,))
            messagebox.showinfo("Éxito", "Usuario eliminado correctamente.")
            self._mostrar_todos()
