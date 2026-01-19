import tkinter as tk
from tkinter import ttk, messagebox

class LoginUI(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._build_ui()

    def _build_ui(self):
        wrap = ttk.LabelFrame(self, text="Inicio de sesión", padding=12)
        wrap.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        ttk.Label(wrap, text="Usuario:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.e_user = ttk.Entry(wrap, width=28); self.e_user.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(wrap, text="Contraseña:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.e_pass = ttk.Entry(wrap, show="*", width=28); self.e_pass.grid(row=1, column=1, padx=5, pady=5)

        ttk.Button(wrap, text="Ingresar", command=self._login).grid(row=2, column=0, columnspan=2, pady=10)
        ttk.Label(wrap, text="Usuario por defecto: admin / admin123", foreground="gray").grid(row=3, column=0, columnspan=2)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

    def _login(self):
        if self.app.auth.login(self.e_user.get().strip(), self.e_pass.get()):
            u = self.app.auth.session_user
            messagebox.showinfo("Éxito", f"Bienvenido, {u['username']} ({u['rol']}).")
            self.app.set_tabs_enabled(True)
            self.app.notebook.select(self.app.tab_clientes)
        else:
            messagebox.showerror("Error", "Credenciales inválidas o usuario inactivo.")