import tkinter as tk
from tkinter import ttk, messagebox
from modules.theme import ModernVetTheme
from datetime import datetime

class NuevaFacturaWindow(tk.Toplevel):
    def __init__(self, parent, db, manager):
        super().__init__(parent)
        self.db = db
        self.manager = manager
        self.title("Nueva Factura")
        self.geometry("600x500")
        self.config(bg=ModernVetTheme.COLORS["card_bg"])
        self.parent = parent

        # ---------- INICIALIZACIONES IMPORTANTES ----------
        self.seleccionados = []  # Lista de servicios agregados (id, nombre, precio)
        self.subtotal = 0.0
        self.iva = 0.0
        self.total = 0.0
        # --------------------------------------------------

        self.servicios = self._cargar_servicios()
        self._build_ui()

    def _cargar_servicios(self):
        return self.manager.servicios()

    def _build_ui(self):
        tk.Label(
            self,
            text="Seleccione Servicios",
            font=("Segoe UI", 12, "bold"),
            bg=ModernVetTheme.COLORS["card_bg"],
        ).pack(pady=10)

        frame = tk.Frame(self, bg=ModernVetTheme.COLORS["card_bg"])
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        # CORREGIDO: Agregar columna Categoría
        self.tree_servicios = ttk.Treeview(
            frame, columns=("ID", "Nombre", "Categoría", "Precio"), show="headings"
        )
        for col in ("ID", "Nombre", "Categoría", "Precio"):
            self.tree_servicios.heading(col, text=col)
            self.tree_servicios.column(col, width=120)

        self.tree_servicios.pack(fill="both", expand=True)

        # CORREGIDO: Insertar servicios correctamente
        for s in self.servicios:
            # s = (id, nombre, categoria, precio)
            try:
                precio = float(s[3])
            except (ValueError, IndexError):
                precio = 0.0
            self.tree_servicios.insert("", "end", values=(s[0], s[1], s[2], precio))

        btn_add = tk.Button(
            self,
            text="➕ Agregar Servicio",
            bg=ModernVetTheme.COLORS["primary"],
            fg="white",
            relief="flat",
            command=self._agregar_servicio,
        )
        btn_add.pack(pady=5)

        # --- Totales ---
        totales_frame = tk.Frame(self, bg=ModernVetTheme.COLORS["card_bg"])
        totales_frame.pack(fill="x", pady=10)

        self.label_subtotal = tk.Label(
            totales_frame, text="Subtotal: $0", bg=ModernVetTheme.COLORS["card_bg"]
        )
        self.label_subtotal.pack(side="left", padx=10)

        self.label_iva = tk.Label(
            totales_frame, text="IVA (19%): $0", bg=ModernVetTheme.COLORS["card_bg"]
        )
        self.label_iva.pack(side="left", padx=10)

        self.label_total = tk.Label(
            totales_frame,
            text="TOTAL: $0",
            font=("Segoe UI", 12, "bold"),
            fg="red",
            bg=ModernVetTheme.COLORS["card_bg"],
        )
        self.label_total.pack(side="right", padx=10)

        tk.Button(
            self,
            text="💾 Guardar Factura",
            bg=ModernVetTheme.COLORS["secondary"],
            fg="white",
            relief="flat",
            command=self._guardar_factura,
        ).pack(pady=10)

    def _agregar_servicio(self):
        sel = self.tree_servicios.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione un servicio para agregar.")
            return

        vals = self.tree_servicios.item(sel[0], "values")
        try:
            sid = int(vals[0])
            nombre = str(vals[1])
            precio = float(vals[3])  # CORREGIDO: columna 3 = Precio
        except (ValueError, IndexError):
            messagebox.showerror("Error", f"El servicio seleccionado no tiene un precio válido: {vals}")
            return

        # Guardar solo id, nombre y precio
        self.seleccionados.append((sid, nombre, precio))
        self._actualizar_totales()

    def _actualizar_totales(self):
        subtotal = 0.0
        for s in self.seleccionados:
            try:
                subtotal += float(s[2])  # CORREGIDO: índice 2 para precio en seleccionados
            except (ValueError, IndexError):
                print("Elemento inválido en seleccionados:", s)
                continue

        self.subtotal = subtotal
        self.iva = self.subtotal * 0.19
        self.total = self.subtotal + self.iva

        self.label_subtotal.config(text=f"Subtotal: ${self.subtotal:,.0f}")
        self.label_iva.config(text=f"IVA (19%): ${self.iva:,.0f}")
        self.label_total.config(text=f"TOTAL: ${self.total:,.0f}")

    def _guardar_factura(self):
        if not self.seleccionados:
            messagebox.showerror("Error", "Debe agregar al menos un servicio antes de guardar la factura.")
            return

        cliente = "CLIENTE DEMO"  # temporal
        fecha = datetime.now().strftime("%Y-%m-%d")

        try:
            # Asegúrate de que esté llamando a 'crear' no a 'crear_factura'
            self.manager.crear(cliente, fecha, self.subtotal, self.iva, self.total)
            messagebox.showinfo("Éxito", "Factura creada correctamente.")
            self.destroy()
            if hasattr(self.parent, "_cargar_facturas"):
                self.parent._cargar_facturas()
        except Exception as e:
            messagebox.showerror("Error", str(e))