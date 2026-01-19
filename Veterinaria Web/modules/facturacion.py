import tkinter as tk
import reportlab
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from modules.theme import ModernVetTheme
from managers.facturacion_manager import FacturacionManager
from modules.nuevafactura import NuevaFacturaWindow
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import inch

class FacturacionUI(tk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent, bg=ModernVetTheme.COLORS["background"])
        self.db = db
        self.manager = FacturacionManager(db)
        self._build_ui()
        self._cargar_facturas()

    def _build_ui(self):
        """Construcción principal de la UI de facturación."""
        main = tk.Frame(self, bg=ModernVetTheme.COLORS["background"])
        main.pack(fill="both", expand=True, padx=20, pady=20)

        # Encabezado
        header = tk.Frame(main, bg=ModernVetTheme.COLORS["background"])
        header.pack(fill="x", pady=(0, 10))
        tk.Label(
            header,
            text="💰 Facturación",
            font=("Segoe UI", 18, "bold"),
            bg=ModernVetTheme.COLORS["background"],
            fg=ModernVetTheme.COLORS["text_primary"],
        ).pack(side="left")

        tk.Button(
            header,
            text="➕ Nueva Factura",
            font=("Segoe UI", 10, "bold"),
            bg=ModernVetTheme.COLORS["primary"],
            fg="white",
            relief="flat",
            padx=12,
            pady=8,
            command=self._abrir_nueva_factura,
        ).pack(side="right")

        # Tabla de facturas
        frame_tabla = tk.Frame(main, bg=ModernVetTheme.COLORS["card_bg"])
        frame_tabla.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(
            frame_tabla,
            columns=("ID", "Fecha", "Cliente", "Subtotal", "IVA", "Total", "Estado"),
            show="headings",
            style="Modern.Treeview",
        )

        for col in ("ID", "Fecha", "Cliente", "Subtotal", "IVA", "Total", "Estado"):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120 if col != "ID" else 80)

        yscroll = ttk.Scrollbar(frame_tabla, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=yscroll.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        yscroll.pack(side="right", fill="y")

        # Botones
        btns = tk.Frame(main, bg=ModernVetTheme.COLORS["background"])
        btns.pack(fill="x", pady=(10, 0))
        tk.Button(
            btns,
            text="✏️ Ver Detalles",
            bg=ModernVetTheme.COLORS["primary"],
            fg="white",
            relief="flat",
            command=self._ver_detalles,
        ).pack(side="left", padx=5)

        tk.Button(
            btns,
            text="🗑️ Eliminar",
            bg=ModernVetTheme.COLORS["danger"],
            fg="white",
            relief="flat",
            command=self._eliminar,
        ).pack(side="left", padx=5)

        tk.Button(
            btns,
            text="💳 Marcar Pagada",
            bg=ModernVetTheme.COLORS["secondary"],
            fg="white",
            relief="flat",
            command=self._pagar,
        ).pack(side="left", padx=5)

        tk.Button(
            btns,
            text="🖨️ Exportar",
            bg=ModernVetTheme.COLORS["card_bg"],
            fg=ModernVetTheme.COLORS["text_primary"],
            relief="solid",
            command=self._exportar,
        ).pack(side="right", padx=5)

    # ------------------------------
    # CRUD DE FACTURAS
    # ------------------------------

    def _cargar_facturas(self):
        """Carga las facturas desde la BD."""
        for i in self.tree.get_children():
            self.tree.delete(i)

        facturas = self.manager.obtener_facturas()
        for f in facturas:
            fid, cliente, fecha, subtotal, iva, total, estado = f
            self.tree.insert(
                "", "end", values=(fid, fecha, cliente, subtotal, iva, total, estado)
            )

    def _abrir_nueva_factura(self):
        """Abre ventana para crear nueva factura."""
        NuevaFacturaWindow(self, self.db, self.manager)

    def _ver_detalles(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione una factura.")
            return
        datos = self.tree.item(sel[0], "values")
        # Abrir ventana de detalle pasando manager
        DetalleFacturaWindow(self, datos, self.manager)

    def _eliminar(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione una factura.")
            return
        fid = self.tree.item(sel[0], "values")[0]
        if messagebox.askyesno("Confirmar", f"¿Eliminar factura {fid}?"):
            self.manager.eliminar(fid)
            self._cargar_facturas()

    def _pagar(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione una factura.")
            return
        fid = self.tree.item(sel[0], "values")[0]
        self.manager.marcar_pagada(fid)
        self._cargar_facturas()

    def _exportar(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione una factura.")
            return
        datos = self.tree.item(sel[0], "values")
        DetalleFacturaWindow(self, datos, self.manager)

class DetalleFacturaWindow(tk.Toplevel):
    def __init__(self, parent, factura_data, manager):
        super().__init__(parent)
        self.factura_data = factura_data
        self.manager = manager
        self.title(f"Detalle de Factura #{factura_data[0]}")
        self.geometry("500x600")
        self.config(bg=ModernVetTheme.COLORS["card_bg"])
        self.resizable(False, False)
        
        # Centrar ventana
        self.transient(parent)
        self.grab_set()
        
        self._build_ui()
    
    def _build_ui(self):
        # Frame principal con padding
        main_frame = tk.Frame(self, bg=ModernVetTheme.COLORS["card_bg"])
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Encabezado
        header_frame = tk.Frame(main_frame, bg=ModernVetTheme.COLORS["primary"], relief="flat")
        header_frame.pack(fill="x", pady=(0, 20))
        
        tk.Label(
            header_frame,
            text=f"🧾 FACTURA #{self.factura_data[0]}",
            font=("Segoe UI", 16, "bold"),
            bg=ModernVetTheme.COLORS["primary"],
            fg="white",
            pady=15
        ).pack()
        
        # Información principal en tarjetas
        self._crear_seccion_info(main_frame)
        self._crear_seccion_totales(main_frame)
        
        # Botones
        btn_frame = tk.Frame(main_frame, bg=ModernVetTheme.COLORS["card_bg"])
        btn_frame.pack(fill="x", pady=(20, 0))
        
        tk.Button(
            btn_frame,
            text="📄 Exportar PDF",
            font=("Segoe UI", 10, "bold"),
            bg=ModernVetTheme.COLORS["secondary"],
            fg="white",
            relief="flat",
            padx=20,
            pady=10,
            command=self._exportar_pdf
        ).pack(side="left", padx=(0, 10))
        
        tk.Button(
            btn_frame,
            text="❌ Cerrar",
            font=("Segoe UI", 10),
            bg=ModernVetTheme.COLORS["card_bg"],
            fg=ModernVetTheme.COLORS["text_primary"],
            relief="solid",
            padx=20,
            pady=10,
            command=self.destroy
        ).pack(side="right")
    
    def _crear_seccion_info(self, parent):
        # Frame con borde para información
        info_frame = tk.LabelFrame(
            parent,
            text="📋 Información General",
            font=("Segoe UI", 11, "bold"),
            bg=ModernVetTheme.COLORS["card_bg"],
            fg=ModernVetTheme.COLORS["text_primary"],
            relief="solid",
            bd=1
        )
        info_frame.pack(fill="x", pady=(0, 15))
        
        # Grid de información
        info_data = [
            ("Cliente:", self.factura_data[1]),
            ("Fecha:", self.factura_data[2]),
            ("Estado:", self.factura_data[6])
        ]
        
        for i, (label, value) in enumerate(info_data):
            row_frame = tk.Frame(info_frame, bg=ModernVetTheme.COLORS["card_bg"])
            row_frame.pack(fill="x", padx=15, pady=8)
            
            tk.Label(
                row_frame,
                text=label,
                font=("Segoe UI", 10, "bold"),
                bg=ModernVetTheme.COLORS["card_bg"],
                fg=ModernVetTheme.COLORS["text_secondary"],
                width=12,
                anchor="w"
            ).pack(side="left")
            
            # Color especial para el estado
            color = ModernVetTheme.COLORS["success"] if value == "Pagada" else ModernVetTheme.COLORS["warning"]
            text_color = "white" if value == "Pagada" else ModernVetTheme.COLORS["text_primary"]
            
            if label == "Estado:":
                estado_label = tk.Label(
                    row_frame,
                    text=value,
                    font=("Segoe UI", 10, "bold"),
                    bg=color,
                    fg=text_color,
                    padx=8,
                    pady=2,
                    relief="flat"
                )
                estado_label.pack(side="left")
            else:
                tk.Label(
                    row_frame,
                    text=value,
                    font=("Segoe UI", 10),
                    bg=ModernVetTheme.COLORS["card_bg"],
                    fg=ModernVetTheme.COLORS["text_primary"],
                    anchor="w"
                ).pack(side="left")
    
    def _crear_seccion_totales(self, parent):
        # Frame para totales
        totales_frame = tk.LabelFrame(
            parent,
            text="💰 Resumen Financiero",
            font=("Segoe UI", 11, "bold"),
            bg=ModernVetTheme.COLORS["card_bg"],
            fg=ModernVetTheme.COLORS["text_primary"],
            relief="solid",
            bd=1
        )
        totales_frame.pack(fill="x")
        
        # Datos financieros
        subtotal = float(self.factura_data[3])
        iva = float(self.factura_data[4])
        total = float(self.factura_data[5])
        
        totales_data = [
            ("Subtotal:", f"${subtotal:,.0f}", ModernVetTheme.COLORS["text_primary"]),
            ("IVA (19%):", f"${iva:,.0f}", ModernVetTheme.COLORS["text_secondary"]),
            ("TOTAL:", f"${total:,.0f}", ModernVetTheme.COLORS["primary"])
        ]
        
        for i, (label, value, color) in enumerate(totales_data):
            row_frame = tk.Frame(totales_frame, bg=ModernVetTheme.COLORS["card_bg"])
            row_frame.pack(fill="x", padx=15, pady=8)
            
            tk.Label(
                row_frame,
                text=label,
                font=("Segoe UI", 11 if label == "TOTAL:" else 10, "bold" if label == "TOTAL:" else "normal"),
                bg=ModernVetTheme.COLORS["card_bg"],
                fg=color,
                width=12,
                anchor="w"
            ).pack(side="left")
            
            tk.Label(
                row_frame,
                text=value,
                font=("Segoe UI", 12 if label == "TOTAL:" else 10, "bold"),
                bg=ModernVetTheme.COLORS["card_bg"],
                fg=color,
                anchor="e"
            ).pack(side="right")
            
            if label == "TOTAL:":
                # Línea separadora antes del total
                separator = tk.Frame(totales_frame, height=1, bg=ModernVetTheme.COLORS["primary"])
                separator.pack(fill="x", padx=15, pady=(5, 0))
    
    def _exportar_pdf(self):
        archivo = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("Archivos PDF", "*.pdf")],
            title="Guardar Factura como PDF"
        )
        
        if archivo:
            try:
                self._generar_pdf_profesional(archivo)
                messagebox.showinfo("Éxito", f"Factura exportada correctamente en:\n{archivo}")
            except Exception as e:
                messagebox.showerror("Error", f"Error al generar PDF:\n{str(e)}")
    
    def _generar_pdf_profesional(self, archivo):
        doc = SimpleDocTemplate(archivo, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Estilo personalizado para el encabezado
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.darkblue,
            alignment=1  # Centrado
        )
        
        # Encabezado de la empresa
        story.append(Paragraph("🏥 VETERINARIA MODERNA", title_style))
        story.append(Paragraph("Sistema de Gestión Veterinaria", styles['Normal']))
        story.append(Paragraph("Tel: (555) 123-4567 | Email: info@vetmoderna.com", styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Información de la factura
        factura_info = [
            ['FACTURA', f"#{self.factura_data[0]}"],
            ['Fecha:', self.factura_data[2]],
            ['Cliente:', self.factura_data[1]],
            ['Estado:', self.factura_data[6]]
        ]
        
        info_table = Table(factura_info, colWidths=[2*inch, 3*inch])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(info_table)
        story.append(Spacer(1, 30))
        
        # Tabla de servicios (simulada - en una implementación real obtendrías los servicios de la BD)
        story.append(Paragraph("SERVICIOS INCLUIDOS", styles['Heading2']))
        
        servicios_data = [
            ['Descripción', 'Precio'],
            ['Consulta General', '$40,000'],
            ['Vacunación', '$60,000'],
        ]
        
        servicios_table = Table(servicios_data, colWidths=[4*inch, 1.5*inch])
        servicios_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(servicios_table)
        story.append(Spacer(1, 30))
        
        # Resumen financiero
        subtotal = float(self.factura_data[3])
        iva = float(self.factura_data[4])
        total = float(self.factura_data[5])
        
        resumen_data = [
            ['Subtotal:', f'${subtotal:,.0f}'],
            ['IVA (19%):', f'${iva:,.0f}'],
            ['TOTAL:', f'${total:,.0f}']
        ]
        
        resumen_table = Table(resumen_data, colWidths=[3*inch, 2*inch])
        resumen_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 14),
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightblue),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(resumen_table)
        story.append(Spacer(1, 40))
        
        # Pie de página
        story.append(Paragraph("Gracias por confiar en nosotros", styles['Normal']))
        story.append(Paragraph("Esta factura fue generada electrónicamente", styles['Italic']))
        
        doc.build(story)

# Modifica tu clase FacturacionUI existente - busca el método _ver_detalles y reemplázalo:

    def _ver_detalles(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione una factura.")
            return
        datos = self.tree.item(sel[0], "values")
        DetalleFacturaWindow(self, datos, self.manager)

    def _exportar(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione una factura.")
            return
        datos = self.tree.item(sel[0], "values")
        DetalleFacturaWindow(self, datos, self.manager)