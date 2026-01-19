from tkinter.ttk import Style

class ModernVetTheme:
    COLORS = {
        'primary': '#2E8B57',
        'primary_light': '#90EE90',
        'secondary': '#4682B4',
        'accent': '#FF6B6B',
        'success': '#32CD32',
        'warning': '#FFD700',
        'danger': '#DC143C',
        'background': '#F8FFFE',
        'card_bg': '#FFFFFF',
        'text_primary': '#2C3E50',
        'text_secondary': '#7F8C8D',
        'border': '#E8F5E8',
        'hover': '#E6F3FF',
    }

    @staticmethod
    def configure_style():
        style = Style()
        style.theme_use('clam')
        style.configure('Modern.TNotebook',
                       background=ModernVetTheme.COLORS['background'],
                       borderwidth=0)
        style.configure('Modern.TNotebook.Tab',
                       background=ModernVetTheme.COLORS['card_bg'],
                       foreground=ModernVetTheme.COLORS['text_primary'],
                       padding=[20, 12],
                       font=('Segoe UI', 10, 'bold'))
        style.map('Modern.TNotebook.Tab',
                 background=[('selected', ModernVetTheme.COLORS['primary']),
                           ('hover', ModernVetTheme.COLORS['hover'])],
                 foreground=[('selected', 'white'),
                           ('hover', ModernVetTheme.COLORS['text_primary'])])
        style.configure('Primary.TButton',
                       background=ModernVetTheme.COLORS['primary'],
                       foreground='white',
                       font=('Segoe UI', 10, 'bold'),
                       padding=[15, 10],
                       borderwidth=0)
        style.map('Primary.TButton',
                 background=[('hover', ModernVetTheme.COLORS['secondary']),
                           ('pressed', '#1e5f3f')])
        style.configure('Secondary.TButton',
                       background=ModernVetTheme.COLORS['card_bg'],
                       foreground=ModernVetTheme.COLORS['primary'],
                       font=('Segoe UI', 9),
                       padding=[12, 8],
                       borderwidth=2,
                       relief='solid')
        style.configure('Danger.TButton',
                       background=ModernVetTheme.COLORS['danger'],
                       foreground='white',
                       font=('Segoe UI', 9, 'bold'),
                       padding=[12, 8])
        style.configure('Card.TFrame',
                       background=ModernVetTheme.COLORS['card_bg'],
                       relief='flat',
                       borderwidth=1,
                       padding=20)
        style.configure('Title.TLabel',
                       background=ModernVetTheme.COLORS['card_bg'],
                       foreground=ModernVetTheme.COLORS['text_primary'],
                       font=('Segoe UI', 16, 'bold'))
        style.configure('Subtitle.TLabel',
                       background=ModernVetTheme.COLORS['card_bg'],
                       foreground=ModernVetTheme.COLORS['text_secondary'],
                       font=('Segoe UI', 10))
        style.configure('Modern.Treeview',
                       background=ModernVetTheme.COLORS['card_bg'],
                       foreground=ModernVetTheme.COLORS['text_primary'],
                       fieldbackground=ModernVetTheme.COLORS['card_bg'],
                       font=('Segoe UI', 9))
        style.configure('Modern.Treeview.Heading',
                       background=ModernVetTheme.COLORS['primary'],
                       foreground='white',
                       font=('Segoe UI', 10, 'bold'))