import ast
import calendar
import copy
import datetime
import keyword
import math
import os
import re
import subprocess
import sys
import tempfile
import time
import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox, colorchooser


# ---------------------------------------------------------------------------
# Configuración general
# ---------------------------------------------------------------------------
FORM_BG = "#f0f0f0"
HANDLE_SIZE = 7

# El formulario interno tiene un borde de 1 px por lado y una barra de título de 30 px.
# Tamaño útil = tamaño del marco - estos márgenes.
FORM_PAD_W = 2
FORM_PAD_H = 32

ALL_TYPES = [
    "Label", "Button", "Entry", "Text", "Checkbutton", "Radiobutton", "Listbox",
    "Scale", "Spinbox", "Frame", "LabelFrame", "Canvas", "Message", "Scrollbar",
    "Menubutton", "PanedWindow", "ScrolledText",
    "Treeview", "Combobox", "Notebook", "Progressbar", "Separator",
    "TButton", "TLabel", "TEntry", "TCheckbutton", "TRadiobutton", "TFrame", "TLabelframe",
    "TScale", "TScrollbar", "TSpinbox", "TPanedwindow", "TSizegrip",
    "Calendario", "SelectorFecha", "Reloj", "RelojAnalogico",
]
# Controles "themed" de ttk: tipo del diseñador -> clase real de ttk
TTK_THEMED = {
    "TButton": "Button", "TLabel": "Label", "TEntry": "Entry", "TCheckbutton": "Checkbutton",
    "TRadiobutton": "Radiobutton", "TFrame": "Frame", "TLabelframe": "Labelframe", "TScale": "Scale",
    "TScrollbar": "Scrollbar", "TSpinbox": "Spinbox", "TPanedwindow": "Panedwindow", "TSizegrip": "Sizegrip",
}
TTK_NATIVE = {"Treeview", "Combobox", "Notebook", "Progressbar", "Separator"}
TTK_WIDGETS = TTK_NATIVE | set(TTK_THEMED)           # todo lo que se crea con ttk.X
# Controles propios (Tkinter no los trae): sus clases se copian dentro del .py exportado
CUSTOM_TYPES = ["Calendario", "SelectorFecha", "Reloj", "RelojAnalogico"]
CUSTOM_DEPS = {"SelectorFecha": ["Calendario"]}
CLASS_NAME = dict(TTK_THEMED)
TK_TYPES = [t for t in ALL_TYPES if t not in TTK_WIDGETS and t not in CUSTOM_TYPES and t != "ScrolledText"]
# Controles que pueden contener a otros (como GroupBox / Panel en Visual Studio)
CONTAINERS = {"Frame", "LabelFrame", "TFrame", "TLabelframe"}
# Controles cuyo texto se cambia con config(text=...)
TEXT_WIDGETS = {"Label", "Button", "Checkbutton", "Radiobutton", "LabelFrame", "Message", "Menubutton",
                "TButton", "TLabel", "TCheckbutton", "TRadiobutton", "TLabelframe"}
ENTRY_TYPES = {"Entry", "TEntry"}
TEXT_BOX_TYPES = {"Text", "ScrolledText"}


def module_of(w_type):
    if w_type in TTK_WIDGETS:
        return "ttk"
    if w_type == "ScrolledText":
        return "scrolledtext"
    return "" if w_type in CUSTOM_TYPES else "tk"


def class_ref(w_type):
    """Cómo se escribe la clase en el código exportado: tk.Label, ttk.Button, Calendario..."""
    module, cls = module_of(w_type), CLASS_NAME.get(w_type, w_type)
    return f"{module}.{cls}" if module else cls


# Controles con contenido editable (columnas, filas, valores, pestañas)
EDITABLE_TYPES = {"Treeview", "Combobox", "Listbox", "Notebook"}

# Texto del botón en la caja de herramientas (si es distinto al nombre real)
DISPLAY_NAME = {
    "LabelFrame": "GroupBox", "TButton": "Button (ttk)", "TLabel": "Label (ttk)", "TEntry": "Entry (ttk)",
    "TCheckbutton": "Checkbutton (ttk)", "TRadiobutton": "Radiobutton (ttk)", "TFrame": "Frame (ttk)",
    "TLabelframe": "GroupBox (ttk)", "TScale": "Scale (ttk)", "TScrollbar": "Scrollbar (ttk)",
    "TSpinbox": "Spinbox (ttk)", "TPanedwindow": "PanedWindow (ttk)", "TSizegrip": "Sizegrip",
}

# Tamaño inicial (ancho, alto) para los que no tienen un tamaño natural útil
DEFAULT_SIZE = {
    "Separator": (150, 2),
    "Scrollbar": (17, 100),
    "Notebook": (220, 140),
    "TScrollbar": (17, 100),
    "TSizegrip": (16, 16),
    "PanedWindow": (200, 100),
    "TPanedwindow": (200, 100),
    "Calendario": (230, 190),
    "SelectorFecha": (140, 24),
}

# Opciones que definen a cada control cuando lo creas desde la caja de herramientas
DEFAULT_EXTRA = {
    "Scale": {"from_": 0, "to": 100, "orient": "horizontal"},
    "Spinbox": {"from_": 0, "to": 10},
    "Scrollbar": {"orient": "vertical"},
    "Frame": {"bd": 1, "relief": "solid"},
    "Canvas": {"bd": 1, "relief": "solid"},
    "Progressbar": {"orient": "horizontal", "value": 50},
    "Separator": {"orient": "horizontal"},
    "TFrame": {"borderwidth": 1, "relief": "solid"},
    "TScale": {"orient": "horizontal"},
    "TScrollbar": {"orient": "vertical"},
    "TPanedwindow": {"orient": "horizontal"},
    "TSpinbox": {"from_": 0, "to": 10},
    "PanedWindow": {"bd": 2, "relief": "sunken"},
    "Menubutton": {"relief": "raised"},
    "Reloj": {"formato": "%H:%M:%S"},
    "SelectorFecha": {"formato": "%d/%m/%Y"},
}

# Cursor de cada manija de redimensionado (n, s, e, w combinados)
HANDLE_CURSORS = {
    "n": "sb_v_double_arrow", "s": "sb_v_double_arrow",
    "e": "sb_h_double_arrow", "w": "sb_h_double_arrow",
    "nw": "size_nw_se", "se": "size_nw_se",
    "ne": "size_ne_sw", "sw": "size_ne_sw",
}

COMBO_VALUES = ["Opción 1", "Opción 2", "Opción 3"]
NOTEBOOK_TABS = ["Pestaña 1", "Pestaña 2"]

# Opciones que el diseñador maneja por su cuenta (no van a "extra")
HANDLED_OPTIONS = {"text", "bg", "background", "width", "height", "values", "columns", "master"}

# Constantes de tkinter (tk.LEFT, tk.BOTH, tk.W...) para entender pack/grid/place al leer un .py
TK_CONSTANTS = {
    "N": "n", "S": "s", "E": "e", "W": "w", "NW": "nw", "NE": "ne", "SW": "sw", "SE": "se",
    "NS": "ns", "EW": "ew", "NSEW": "nsew", "CENTER": "center",
    "LEFT": "left", "RIGHT": "right", "TOP": "top", "BOTTOM": "bottom",
    "BOTH": "both", "X": "x", "Y": "y", "NONE": "none",
    "YES": 1, "NO": 0, "TRUE": 1, "FALSE": 0, "ON": 1, "OFF": 0,
    "HORIZONTAL": "horizontal", "VERTICAL": "vertical",
    "END": "end", "INSERT": "insert", "ALL": "all",
    "WORD": "word", "CHAR": "char",
    "SOLID": "solid", "RAISED": "raised", "SUNKEN": "sunken", "FLAT": "flat",
    "GROOVE": "groove", "RIDGE": "ridge",
    "DISABLED": "disabled", "NORMAL": "normal", "ACTIVE": "active", "HIDDEN": "hidden",
    "BOLD": "bold", "ITALIC": "italic",
    "SINGLE": "single", "BROWSE": "browse", "MULTIPLE": "multiple", "EXTENDED": "extended",
}
# Nombres típicos de la ventana principal en el código de la gente
FORM_NAMES = {"self", "root", "master", "window", "app", "ventana", "win", "raiz", "main", "ventana_principal"}
# Métodos que configuran cómo se reparte el espacio dentro de un contenedor
CFG_METHODS = {
    "grid_columnconfigure", "grid_rowconfigure", "columnconfigure", "rowconfigure",
    "pack_propagate", "grid_propagate", "propagate",
}


def default_data(w_type, styled=True):
    """Contenido editable de cada tipo (columnas, filas, valores, pestañas)."""
    if w_type == "Treeview":
        if styled:
            return {
                "columns": ["Columna 1", "Columna 2", "Columna 3"],
                "rows": [["Dato 1", "Dato 2", "Dato 3"], ["Dato 4", "Dato 5", "Dato 6"]],
            }
        return {"columns": [], "rows": []}
    if w_type in ("Combobox", "Listbox"):
        return {"values": list(COMBO_VALUES) if styled else []}
    if w_type == "Notebook":
        return {"tabs": list(NOTEBOOK_TABS) if styled else []}
    return {}


# ===========================================================================
# MODELO: lector de código Tkinter (.py -> lista de controles)
# No usa ninguna ventana: solo analiza el código con el módulo `ast`.
# ===========================================================================
def _literal(node, default=None):
    try:
        return ast.literal_eval(node)
    except Exception:
        return default


def _to_int(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _as_list(value):
    if isinstance(value, str):
        return value.split()
    try:
        return [str(v) for v in value]
    except TypeError:
        return []


class TkCodeParser(ast.NodeVisitor):
    UNSUPPORTED = {"Toplevel", "Menu", "OptionMenu", "LabeledScale"}
    TTK_RENAME = {"LabelFrame": "Labelframe", "PanedWindow": "Panedwindow"}

    def __init__(self):
        self.title = None
        self.size = None            # (ancho, alto) útil del formulario
        self.widgets = []           # controles en orden de creación
        self.by_name = {}           # clave de variable -> control
        self.tab_pages = {}         # Frame usado como página de un Notebook -> Notebook
        self.tk_aliases = {"tk", "tkinter"}
        self.ttk_aliases = {"ttk"}
        self.st_aliases = {"scrolledtext"}
        self.name_modules = {}      # nombre importado directo -> (módulo, nombre real)
        self.star_tk = False
        self.star_ttk = False
        self.dropped_options = 0
        self.unsupported = set()
        self.converted = set()
        self.tab_children = False
        self.anon = 0
        self.seq = 0                # orden en que se llamó a pack/grid/place
        self.form_cfg = []          # columnconfigure, pack_propagate... de la ventana principal
        self.form_bg = None

    # ---------------- imports ----------------
    def visit_Import(self, node):
        for alias in node.names:
            if alias.name == "tkinter":
                self.tk_aliases.add(alias.asname or "tkinter")
            elif alias.name == "tkinter.ttk":
                self.ttk_aliases.add(alias.asname or "tkinter.ttk")

    def visit_ImportFrom(self, node):
        if node.module == "tkinter":
            for a in node.names:
                if a.name == "*":
                    self.star_tk = True
                elif a.name == "ttk":
                    self.ttk_aliases.add(a.asname or "ttk")
                elif a.name == "scrolledtext":
                    self.st_aliases.add(a.asname or "scrolledtext")
                else:
                    self.name_modules[a.asname or a.name] = ("tk", a.name)
        elif node.module == "tkinter.scrolledtext":
            for a in node.names:
                self.name_modules[a.asname or a.name] = ("scrolledtext", a.name)
        elif node.module == "tkinter.ttk":
            for a in node.names:
                if a.name == "*":
                    self.star_ttk = True
                else:
                    self.name_modules[a.asname or a.name] = ("ttk", a.name)

    # ---------------- utilidades ----------------
    @staticmethod
    def key(node):
        if isinstance(node, (ast.Name, ast.Attribute)):
            return ast.unparse(node)
        return None

    def value(self, node):
        """Evalúa un valor del código. Devuelve (se_pudo, valor). Entiende tk.LEFT, tk.W + tk.E, etc."""
        try:
            return True, ast.literal_eval(node)
        except Exception:
            pass
        if isinstance(node, ast.Attribute) and node.attr in TK_CONSTANTS:
            if ast.unparse(node.value) in (self.tk_aliases | self.ttk_aliases):
                return True, TK_CONSTANTS[node.attr]
        if isinstance(node, ast.Name) and node.id in TK_CONSTANTS:
            if self.star_tk or node.id in self.name_modules:
                return True, TK_CONSTANTS[node.id]
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            ok1, a = self.value(node.left)
            ok2, b = self.value(node.right)
            if ok1 and ok2 and isinstance(a, str) and isinstance(b, str):
                return True, a + b
        if isinstance(node, (ast.Tuple, ast.List)):
            parts = [self.value(e) for e in node.elts]
            if all(ok for ok, _ in parts):
                return True, tuple(v for _, v in parts)
        return False, None

    def lit(self, node, default=None):
        ok, val = self.value(node)
        return val if ok else default

    @staticmethod
    def is_form(key):
        return bool(key) and key.split(".")[-1] in FORM_NAMES

    def widget_kind(self, call):
        """Si la llamada crea un control soportado devuelve su tipo, si no None."""
        f = call.func
        if isinstance(f, ast.Attribute):
            base = ast.unparse(f.value)
            if base in self.tk_aliases:
                mod, name = "tk", f.attr
            elif base in self.ttk_aliases:
                mod, name = "ttk", f.attr
            elif base in self.st_aliases:
                mod, name = "scrolledtext", f.attr
            else:
                return None
        elif isinstance(f, ast.Name):
            if f.id in CUSTOM_TYPES:
                return f.id
            if f.id in self.name_modules:
                mod, name = self.name_modules[f.id]
            elif f.id in TTK_NATIVE and self.star_ttk:
                mod, name = "ttk", f.id
            elif self.star_tk:
                mod, name = "tk", f.id
            elif self.star_ttk:
                mod, name = "ttk", f.id
            else:
                return None
        else:
            return None

        if mod == "scrolledtext":
            return "ScrolledText" if name == "ScrolledText" else None
        if mod == "ttk":
            name = self.TTK_RENAME.get(name, name)
            if name in TTK_NATIVE:
                return name
            if "T" + name in TTK_THEMED:
                return "T" + name
        elif name in TK_TYPES:
            return name
        if name in self.UNSUPPORTED:
            self.unsupported.add(name)
        return None

    @staticmethod
    def parent_key(call):
        if call.args:
            return TkCodeParser.key(call.args[0])
        for kw in call.keywords:
            if kw.arg == "master":
                return TkCodeParser.key(kw.value)
        return None

    def apply_kwargs(self, wd, keywords):
        for kw in keywords:
            k = kw.arg
            if k is None:                      # **kwargs
                self.dropped_options += 1
                continue
            if k == "master":
                continue
            ok, val = self.value(kw.value)
            if not ok:                         # command=..., textvariable=..., etc.
                self.dropped_options += 1
                continue

            if k == "text":
                wd["text"] = str(val)
            elif k in ("bg", "background"):
                wd["bg"] = str(val)
            elif k == "width":
                wd["opt_w"] = _to_int(val)
            elif k == "height":
                wd["opt_h"] = _to_int(val)
            elif k == "values":
                wd["data"]["values"] = _as_list(val)
            elif k == "columns":
                wd["col_ids"] = _as_list(val)
            elif k in ("show", "style") and wd["type"] == "Treeview":
                continue
            elif k == "style":
                continue
            else:
                wd["extra"][k] = val

    def new_widget(self, call, kind, var_key):
        pkey = self.parent_key(call)
        parent = self.by_name.get(pkey)

        # Frames que se usan como páginas de un Notebook: no son controles propios
        if parent is not None and parent["type"] == "Notebook":
            if var_key:
                self.tab_pages[var_key] = parent
            return None
        if pkey in self.tab_pages:
            parent = self.tab_pages[pkey]["parent"]
            self.tab_children = True
        while parent is not None and parent["type"] not in CONTAINERS:
            parent = parent["parent"]

        if var_key:
            name = var_key.split(".")[-1]
        else:
            self.anon += 1
            name = f"{kind.lower()}_anon{self.anon}"

        wd = {
            "type": kind, "name": name, "parent": parent, "text": None, "bg": "",
            "geom": None, "cfg": [], "opt_w": None, "opt_h": None,
            "extra": {}, "data": {}, "col_ids": None, "headings": {},
        }
        self.apply_kwargs(wd, call.keywords)
        self.widgets.append(wd)
        if var_key:
            self.by_name[var_key] = wd
        return wd

    def set_geometry(self, wd, method, call):
        """Guarda las opciones de pack/grid/place tal cual; el motor real de Tk las interpretará."""
        self.seq += 1
        opts = {}
        for kw in call.keywords:
            if kw.arg is None or kw.arg in ("in_", "before", "after"):
                self.dropped_options += 1
                continue
            ok, val = self.value(kw.value)
            if ok:
                opts[kw.arg] = val
            else:
                self.dropped_options += 1
        wd["geom"] = {"method": method, "opts": opts, "seq": self.seq}

    def cfg_entry(self, method, call):
        args = []
        for a in call.args:
            ok, v = self.value(a)
            if not ok:
                return None
            args.append(v)
        kwargs = {}
        for kw in call.keywords:
            ok, v = self.value(kw.value)
            if kw.arg is None or not ok:
                return None
            kwargs[kw.arg] = v
        return (method, tuple(args), kwargs)

    # ---------------- recorrido ----------------
    def visit_ClassDef(self, node):
        if node.name in CUSTOM_TYPES:     # nuestras clases auxiliares: no son pantallas del usuario
            return
        self.generic_visit(node)

    def visit_Assign(self, node):
        if isinstance(node.value, ast.Call):
            var_key = self.key(node.targets[0]) if node.targets else None
            self.handle_call(node.value, var_key)

    def visit_Expr(self, node):
        if isinstance(node.value, ast.Call):
            self.handle_call(node.value, None)

    def handle_call(self, call, var_key):
        kind = self.widget_kind(call)
        if kind:
            self.new_widget(call, kind, var_key)
            return

        f = call.func
        if not isinstance(f, ast.Attribute):
            return
        method, base = f.attr, f.value

        # Encadenado: tk.Label(...).pack()
        if isinstance(base, ast.Call) and method in ("place", "pack", "grid"):
            inner = self.widget_kind(base)
            if inner:
                wd = self.new_widget(base, inner, None)
                if wd:
                    self.set_geometry(wd, method, call)
            return

        bkey = self.key(base)
        wd = self.by_name.get(bkey)
        args = call.args

        # La ventana principal: título, tamaño, reglas de grid, color de fondo
        if wd is None:
            if method in ("title", "wm_title") and args:
                text = self.lit(args[0])
                if isinstance(text, str) and self.title is None:
                    self.title = text
            elif method in ("geometry", "wm_geometry") and args:
                text = self.lit(args[0])
                match = re.match(r"\s*(\d+)\s*x\s*(\d+)", text) if isinstance(text, str) else None
                if match and self.size is None:
                    self.size = (int(match.group(1)), int(match.group(2)))
            elif self.is_form(bkey) and bkey not in self.tab_pages:
                if method in CFG_METHODS:
                    entry = self.cfg_entry(method, call)
                    if entry:
                        self.form_cfg.append(entry)
                elif method in ("config", "configure"):
                    for kw in call.keywords:
                        if kw.arg in ("bg", "background"):
                            val = self.lit(kw.value)
                            if isinstance(val, str):
                                self.form_bg = val
            return

        t = wd["type"]
        if method in ("place", "pack", "grid"):
            self.set_geometry(wd, method, call)
        elif method in CFG_METHODS:
            entry = self.cfg_entry(method, call)
            if entry:
                wd["cfg"].append(entry)
        elif method == "heading" and t == "Treeview" and args:
            col = self.lit(args[0])
            for kw in call.keywords:
                if kw.arg == "text":
                    wd["headings"][str(col)] = str(self.lit(kw.value, col))
        elif method == "insert":
            value = self.lit(args[1]) if len(args) >= 2 else None
            if t == "Treeview":
                for kw in call.keywords:
                    if kw.arg == "values":
                        wd["data"].setdefault("rows", []).append(
                            [str(v) for v in _as_list(self.lit(kw.value, []))])
            elif t == "Listbox" and isinstance(value, str):
                wd["data"].setdefault("values", []).append(value)
            elif t in ("Entry", "Text") and isinstance(value, str):
                wd["text"] = (wd["text"] or "") + value
        elif method == "set" and t == "Combobox" and args:
            value = self.lit(args[0])
            if isinstance(value, str):
                wd["text"] = value
        elif method == "add" and t == "Notebook":
            tabs = wd["data"].setdefault("tabs", [])
            label = f"Pestaña {len(tabs) + 1}"
            for kw in call.keywords:
                if kw.arg == "text":
                    label = str(self.lit(kw.value, label))
            tabs.append(label)
        elif method in ("config", "configure"):
            self.apply_kwargs(wd, call.keywords)

    def result(self):
        for wd in self.widgets:
            if wd["type"] == "Treeview" and wd["col_ids"]:
                wd["data"]["columns"] = [wd["headings"].get(c, c) for c in wd["col_ids"]]
        return {
            "title": self.title, "size": self.size, "widgets": self.widgets,
            "form_cfg": self.form_cfg, "form_bg": self.form_bg,
            "dropped_options": self.dropped_options, "unsupported": sorted(self.unsupported),
            "converted": sorted(self.converted), "tab_children": self.tab_children,
        }


def parse_tk_source(source):
    parser = TkCodeParser()
    parser.visit(ast.parse(source))
    return parser.result()


# ===========================================================================
# CONTROLES PROPIOS (calendario, relojes): Tkinter no los trae
# El texto de cada clase se usa en el diseñador y también se copia al .py exportado.
# ===========================================================================
CUSTOM_SOURCES = {
    'Calendario': 'class Calendario(tk.Frame):\n    """Calendario mensual. get() devuelve la fecha elegida y command(fecha) se llama al elegir una."""\n\n    MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",\n             "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]\n    DIAS = ["Lu", "Ma", "Mi", "Ju", "Vi", "Sá", "Do"]\n\n    def __init__(self, master=None, command=None, **kw):\n        super().__init__(master, **kw)\n        hoy = datetime.date.today()\n        self.anio, self.mes, self.fecha = hoy.year, hoy.month, hoy\n        self.command = command\n        for col in range(7):\n            self.grid_columnconfigure(col, weight=1, uniform="dia")\n        for fila in range(8):\n            self.grid_rowconfigure(fila, weight=1)\n        tk.Button(self, text="◀", relief="flat", command=lambda: self._mover(-1)).grid(\n            row=0, column=0, sticky="nsew")\n        self.titulo = tk.Label(self, font=("Segoe UI", 10, "bold"))\n        self.titulo.grid(row=0, column=1, columnspan=5, sticky="nsew")\n        tk.Button(self, text="▶", relief="flat", command=lambda: self._mover(1)).grid(\n            row=0, column=6, sticky="nsew")\n        for col, dia in enumerate(self.DIAS):\n            tk.Label(self, text=dia, fg="#666666").grid(row=1, column=col, sticky="nsew")\n        self.celdas = []\n        for i in range(42):\n            boton = tk.Button(self, relief="flat", width=3, bd=0)\n            boton.grid(row=2 + i // 7, column=i % 7, sticky="nsew")\n            self.celdas.append(boton)\n        self._dibujar()\n\n    def _mover(self, delta):\n        indice = self.anio * 12 + (self.mes - 1) + delta\n        self.anio, self.mes = indice // 12, indice % 12 + 1\n        self._dibujar()\n\n    def _dibujar(self):\n        self.titulo.config(text=f"{self.MESES[self.mes - 1]} {self.anio}")\n        semanas = calendar.monthcalendar(self.anio, self.mes)\n        semanas += [[0] * 7] * (6 - len(semanas))\n        fondo = self.cget("bg")\n        for i, boton in enumerate(self.celdas):\n            dia = semanas[i // 7][i % 7]\n            if dia == 0:\n                boton.config(text="", state="disabled", bg=fondo)\n                continue\n            elegido = datetime.date(self.anio, self.mes, dia) == self.fecha\n            boton.config(text=str(dia), state="normal", bg="#0078d7" if elegido else fondo,\n                         fg="white" if elegido else "black", command=lambda d=dia: self._elegir(d))\n\n    def _elegir(self, dia):\n        self.fecha = datetime.date(self.anio, self.mes, dia)\n        self._dibujar()\n        if self.command:\n            self.command(self.fecha)\n\n    def get(self):\n        return self.fecha',
    'SelectorFecha': 'class SelectorFecha(tk.Frame):\n    """Caja de fecha con botón que abre un calendario (como el DateTimePicker de C#)."""\n\n    def __init__(self, master=None, formato="%d/%m/%Y", **kw):\n        super().__init__(master, **kw)\n        self.formato = formato\n        self.fecha = datetime.date.today()\n        self.var = tk.StringVar(value=self.fecha.strftime(formato))\n        tk.Entry(self, textvariable=self.var).pack(side="left", fill="both", expand=True)\n        tk.Button(self, text="▾", width=2, command=self._abrir).pack(side="right", fill="y")\n\n    def configure(self, cnf=None, **kw):\n        if "formato" in kw:\n            self.formato = kw.pop("formato")\n            self.var.set(self.fecha.strftime(self.formato))\n        if cnf or kw:\n            return super().configure(cnf, **kw)\n\n    config = configure\n\n    def _abrir(self):\n        top = tk.Toplevel(self)\n        top.overrideredirect(True)\n        top.geometry(f"+{self.winfo_rootx()}+{self.winfo_rooty() + self.winfo_height()}")\n        Calendario(top, command=lambda f: self._elegir(f, top)).pack()\n        top.bind("<Escape>", lambda e: top.destroy())\n        top.focus_force()\n\n    def _elegir(self, fecha, top):\n        self.fecha = fecha\n        self.var.set(fecha.strftime(self.formato))\n        top.destroy()\n\n    def get(self):\n        return self.fecha',
    'Reloj': 'class Reloj(tk.Label):\n    """Reloj digital que se actualiza cada segundo. \'formato\' usa la sintaxis de time.strftime."""\n\n    def __init__(self, master=None, formato="%H:%M:%S", **kw):\n        kw.setdefault("font", ("Consolas", 20))\n        super().__init__(master, **kw)\n        self.formato = formato\n        self._tick()\n\n    def configure(self, cnf=None, **kw):\n        if "formato" in kw:\n            self.formato = kw.pop("formato")\n        if cnf or kw:\n            return super().configure(cnf, **kw)\n\n    config = configure\n\n    def _tick(self):\n        if not self.winfo_exists():\n            return\n        super().configure(text=time.strftime(self.formato))\n        self.after(1000, self._tick)',
    'RelojAnalogico': 'class RelojAnalogico(tk.Canvas):\n    """Reloj de agujas que se actualiza cada segundo y se adapta al tamaño del control."""\n\n    def __init__(self, master=None, **kw):\n        kw.setdefault("width", 150)\n        kw.setdefault("height", 150)\n        kw.setdefault("highlightthickness", 0)\n        super().__init__(master, **kw)\n        self.bind("<Configure>", lambda e: self._dibujar())\n        self._tick()\n\n    def _dibujar(self):\n        self.delete("all")\n        ancho, alto = self.winfo_width(), self.winfo_height()\n        if ancho < 20 or alto < 20:\n            return\n        cx, cy, r = ancho / 2, alto / 2, min(ancho, alto) / 2 - 4\n        self.create_oval(cx - r, cy - r, cx + r, cy + r, width=2)\n        for i in range(12):\n            a = math.radians(i * 30)\n            self.create_line(cx + math.sin(a) * r * 0.88, cy - math.cos(a) * r * 0.88,\n                             cx + math.sin(a) * r * 0.97, cy - math.cos(a) * r * 0.97, width=2)\n        t = time.localtime()\n        agujas = (((t.tm_hour % 12) + t.tm_min / 60) * 30, 0.5, 4), (t.tm_min * 6, 0.75, 3), (t.tm_sec * 6, 0.85, 1)\n        for grados, largo, grosor in agujas:\n            a = math.radians(grados)\n            self.create_line(cx, cy, cx + math.sin(a) * r * largo, cy - math.cos(a) * r * largo, width=grosor)\n\n    def _tick(self):\n        if not self.winfo_exists():\n            return\n        self._dibujar()\n        self.after(1000, self._tick)',
}


def build_custom_classes():
    ns = {"tk": tk, "ttk": ttk, "calendar": calendar, "datetime": datetime, "math": math, "time": time}
    exec("\n\n".join(CUSTOM_SOURCES[n] for n in CUSTOM_TYPES), ns)
    return {n: ns[n] for n in CUSTOM_TYPES}


CUSTOM_CLASSES = build_custom_classes()


# ===========================================================================
# TEMA OSCURO (estilo Visual Studio) Y CONTROLES PROPIOS
# ===========================================================================
BG_APP = "#1f1f1f"
BG_PANEL = "#252526"
BG_HEADER = "#2d2d30"
BG_FIELD = "#3c3c3c"
BG_HOVER = "#3e3e42"
BG_SELECT = "#094771"
SURFACE_BG = "#1e1e1e"
FG = "#cccccc"
FG_DIM = "#858585"
FG_WHITE = "#ffffff"
ACCENT = "#007acc"
BORDER = "#3f3f46"
UI_FONT = ("Segoe UI", 9)
UI_FONT_BOLD = ("Segoe UI", 9, "bold")
MONO_FONT = ("Consolas", 10)
GRID_STEP = 8

# Cuadro de herramientas: categorías y su equivalente en Windows Forms (C#)
TOOLBOX = [
    ("Controles comunes", ["Label", "Button", "Entry", "Text", "ScrolledText", "Checkbutton", "Radiobutton",
                           "Listbox", "Combobox", "Spinbox", "Scale", "Message", "Menubutton"]),
    ("Fecha y hora", ["Calendario", "SelectorFecha", "Reloj", "RelojAnalogico"]),
    ("Contenedores", ["Frame", "LabelFrame", "Notebook", "PanedWindow", "Canvas"]),
    ("Datos y estado", ["Treeview", "Progressbar", "Separator", "Scrollbar"]),
    ("Controles ttk (temas)", ["TButton", "TLabel", "TEntry", "TCheckbutton", "TRadiobutton", "TSpinbox",
                               "TScale", "TFrame", "TLabelframe", "TPanedwindow", "TScrollbar", "TSizegrip"]),
]
VS_EQUIV = {
    "Label": "Label", "Button": "Button", "Entry": "TextBox", "Text": "RichTextBox",
    "ScrolledText": "RichTextBox + scroll", "Menubutton": "MenuStrip / DropDownButton",
    "Checkbutton": "CheckBox", "Radiobutton": "RadioButton", "Listbox": "ListBox",
    "Combobox": "ComboBox", "Spinbox": "NumericUpDown", "Scale": "TrackBar",
    "Message": "Label (multilínea)", "Frame": "Panel", "LabelFrame": "GroupBox",
    "Notebook": "TabControl", "PanedWindow": "SplitContainer", "Canvas": "PictureBox",
    "Treeview": "DataGridView", "Progressbar": "ProgressBar", "Separator": "Line", "Scrollbar": "VScrollBar",
    "Calendario": "MonthCalendar", "SelectorFecha": "DateTimePicker", "Reloj": "Label + Timer",
    "RelojAnalogico": "Reloj (Timer + GDI)",
    "TButton": "Button", "TLabel": "Label", "TEntry": "TextBox", "TCheckbutton": "CheckBox",
    "TRadiobutton": "RadioButton", "TSpinbox": "NumericUpDown", "TScale": "TrackBar", "TFrame": "Panel",
    "TLabelframe": "GroupBox", "TPanedwindow": "SplitContainer", "TScrollbar": "VScrollBar",
    "TSizegrip": "SizeGrip",
}
RELIEFS = ["flat", "raised", "sunken", "groove", "ridge", "solid"]


def build_icons(master):
    """Íconos de 16x16 dibujados con rectángulos de color (sin archivos de imagen)."""
    C, O, Y, D, G = "#9cdcfe", "#ce9178", "#dcdcaa", "#c586c0", "#6a9955"

    def box(c, x1, y1, x2, y2):
        return [(c, x1, y1, x2, y1 + 1), (c, x1, y2 - 1, x2, y2),
                (c, x1, y1, x1 + 1, y2), (c, x2 - 1, y1, x2, y2)]

    specs = {
        "Label": [(C, 2, 3, 13, 5), (C, 2, 7, 10, 9), (C, 2, 11, 13, 13)],
        "Button": box(O, 1, 4, 15, 12) + [(O, 5, 7, 11, 9)],
        "Entry": box(C, 1, 5, 15, 11) + [(C, 3, 7, 4, 9)],
        "Text": box(C, 1, 2, 15, 14) + [(C, 3, 4, 12, 5), (C, 3, 7, 12, 8), (C, 3, 10, 9, 11)],
        "Checkbutton": box(C, 2, 2, 9, 9) + [(G, 4, 4, 7, 7), (C, 11, 5, 15, 6)],
        "Radiobutton": [(C, 3, 3, 8, 8), (C, 11, 5, 15, 6)],
        "Listbox": box(C, 1, 1, 15, 15) + [(C, 3, 4, 12, 5), (C, 3, 7, 12, 8), (C, 3, 10, 12, 11)],
        "Combobox": box(C, 1, 4, 15, 12) + [(C, 10, 7, 13, 8)],
        "Spinbox": box(C, 1, 4, 11, 12) + [(C, 12, 4, 15, 7), (C, 12, 9, 15, 12)],
        "Scale": [(C, 1, 7, 15, 9), (O, 6, 4, 9, 12)],
        "Message": [(C, 2, 3, 13, 5), (C, 2, 7, 13, 9), (C, 2, 11, 8, 13)],
        "Frame": box(Y, 1, 3, 15, 13),
        "LabelFrame": box(Y, 1, 4, 15, 14) + [(Y, 3, 2, 8, 5)],
        "Notebook": box(Y, 1, 5, 15, 14) + [(Y, 1, 2, 7, 5)],
        "Canvas": box(Y, 1, 2, 15, 14) + [(Y, 4, 5, 9, 10)],
        "Treeview": box(D, 1, 2, 15, 14) + [(D, 1, 5, 15, 6), (D, 6, 2, 7, 14), (D, 10, 2, 11, 14)],
        "Progressbar": box(D, 1, 5, 15, 11) + [(G, 2, 6, 9, 10)],
        "Separator": [(D, 1, 7, 15, 9)],
        "Scrollbar": box(D, 6, 1, 10, 15) + [(D, 7, 3, 9, 8)],
        "form": box(C, 1, 2, 15, 14) + [(C, 1, 2, 15, 5)],
        "ScrolledText": box(C, 1, 2, 15, 14) + [(C, 3, 4, 10, 5), (C, 3, 8, 10, 9), (D, 12, 3, 14, 12)],
        "Menubutton": box(O, 1, 4, 15, 12) + [(O, 3, 7, 9, 8), (O, 11, 6, 13, 8)],
        "PanedWindow": box(Y, 1, 2, 15, 14) + [(Y, 7, 2, 9, 14)],
        "Calendario": box(G, 1, 2, 15, 14) + [(G, 1, 5, 15, 6)] + [(G, x, y, x + 2, y + 2) for x in (3, 7, 11) for y in (8, 11)],
        "SelectorFecha": box(G, 1, 4, 15, 12) + [(G, 3, 7, 9, 8), (G, 11, 7, 13, 9)],
        "Reloj": box(G, 1, 4, 15, 12) + [(G, 3, 6, 5, 10), (G, 7, 6, 9, 10), (G, 11, 6, 13, 10)],
        "RelojAnalogico": box(G, 2, 2, 14, 14) + [(G, 7, 4, 8, 8), (G, 8, 8, 11, 9)],
        "TButton": box(C, 1, 4, 15, 12) + [(C, 5, 7, 11, 9)],
        "TLabel": [(G, 2, 3, 13, 5), (G, 2, 7, 10, 9), (G, 2, 11, 13, 13)],
        "TEntry": box(G, 1, 5, 15, 11) + [(G, 3, 7, 4, 9)],
        "TCheckbutton": box(G, 2, 2, 9, 9) + [(C, 4, 4, 7, 7), (G, 11, 5, 15, 6)],
        "TRadiobutton": [(G, 3, 3, 8, 8), (G, 11, 5, 15, 6)],
        "TSpinbox": box(G, 1, 4, 11, 12) + [(G, 12, 4, 15, 7), (G, 12, 9, 15, 12)],
        "TScale": [(G, 1, 7, 15, 9), (C, 6, 4, 9, 12)],
        "TFrame": box(G, 1, 3, 15, 13),
        "TLabelframe": box(G, 1, 4, 15, 14) + [(G, 3, 2, 8, 5)],
        "TPanedwindow": box(G, 1, 2, 15, 14) + [(G, 7, 2, 9, 14)],
        "TScrollbar": box(G, 6, 1, 10, 15) + [(G, 7, 3, 9, 8)],
        "TSizegrip": [(G, 11, 11, 13, 13), (G, 7, 11, 9, 13), (G, 11, 7, 13, 9)],
    }
    icons = {}
    for name, rects in specs.items():
        img = tk.PhotoImage(master=master, width=16, height=16)
        for color, x1, y1, x2, y2 in rects:
            img.put(color, to=(x1, y1, x2, y2))
        icons[name] = img
    return icons


# Rueda del ratón: se enruta al control desplazable que esté bajo el puntero
SCROLLABLES = {}


def register_scroll(widget, target=None):
    SCROLLABLES[widget] = target or widget
    if isinstance(widget, tk.Text):   # el Text trae su propia rueda: la sustituimos para no desplazar doble
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            widget.bind(seq, lambda e: (on_mouse_wheel(e), "break")[1])


def on_mouse_wheel(event):
    try:
        w = event.widget.winfo_containing(event.x_root, event.y_root)
    except (KeyError, tk.TclError):
        return
    while w is not None:
        if w in SCROLLABLES:
            up = getattr(event, "delta", 0) > 0 or getattr(event, "num", 0) == 4
            SCROLLABLES[w].yview_scroll(-3 if up else 3, "units")
            return
        w = getattr(w, "master", None)


class DarkScrollbar(tk.Canvas):
    """Barra de desplazamiento oscura y delgada (la nativa de Windows no se puede teñir)."""

    def __init__(self, parent, orient="vertical", command=None):
        thick = 12
        self.vertical = orient == "vertical"
        kw = {"width": thick} if self.vertical else {"height": thick}
        super().__init__(parent, bg=BG_PANEL, highlightthickness=0, **kw)
        self.command = command
        self.first, self.last = 0.0, 1.0
        self.offset = 0.0
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<ButtonPress-1>", self.on_press)
        self.bind("<B1-Motion>", self.on_drag)

    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self.redraw()

    def length(self):
        return max(1, self.winfo_height() if self.vertical else self.winfo_width())

    def redraw(self):
        self.delete("all")
        if self.last - self.first >= 0.999:
            return
        a, b = self.first * self.length(), self.last * self.length()
        if self.vertical:
            self.create_rectangle(3, a, 9, b, fill="#5a5a5e", outline="")
        else:
            self.create_rectangle(a, 3, b, 9, fill="#5a5a5e", outline="")

    def fraction(self, event):
        return (event.y if self.vertical else event.x) / self.length()

    def on_press(self, event):
        frac = self.fraction(event)
        if self.first <= frac <= self.last:
            self.offset = frac - self.first
        else:
            self.offset = (self.last - self.first) / 2
            self.command("moveto", frac - self.offset)

    def on_drag(self, event):
        if self.command:
            self.command("moveto", self.fraction(event) - self.offset)


class TreeList(tk.Frame):
    """Lista tipo árbol (íconos, sangría, encabezados) hecha con un Text: tema oscuro total."""

    def __init__(self, parent, **callbacks):
        super().__init__(parent, bg=BG_PANEL)
        self.cb = callbacks
        self.ids = []
        self.selected = None
        self.pressed = None
        self.hover_line = None
        self.text = tk.Text(
            self, bg=BG_PANEL, fg=FG, bd=0, highlightthickness=0, wrap="none", cursor="arrow",
            state="disabled", font=UI_FONT, spacing1=3, spacing3=3, padx=0, pady=2, takefocus=0
        )
        self.sb = DarkScrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=self.sb.set)
        self.text.pack(side="left", fill="both", expand=True)
        self.sb.pack(side="right", fill="y")
        register_scroll(self.text)

        t = self.text
        t.tag_configure("header", foreground=FG_WHITE, font=UI_FONT_BOLD)
        t.tag_configure("dim", foreground=FG_DIM)
        t.tag_configure("hover", background="#2a2d2e")
        t.tag_configure("row_sel", background=BG_SELECT, foreground=FG_WHITE)
        for i in range(10):
            t.tag_configure(f"ind{i}", lmargin1=6 + 16 * i, lmargin2=6 + 16 * i)
        t.tag_raise("row_sel")
        t.bind("<ButtonPress-1>", self.on_press)
        t.bind("<B1-Motion>", self.on_motion)
        t.bind("<ButtonRelease-1>", self.on_release)
        t.bind("<Double-Button-1>", self.on_double)
        t.bind("<Button-3>", self.on_context)
        t.bind("<Motion>", self.on_hover)
        t.bind("<Leave>", lambda e: self.clear_hover())

    def set_rows(self, rows):
        """rows: (id, texto, ícono|None, sangría, 'item'|'header', pista)"""
        t = self.text
        t.config(state="normal")
        t.delete("1.0", "end")
        self.ids = []
        for n, (rid, label, icon, indent, kind, hint) in enumerate(rows, start=1):
            if n > 1:
                t.insert("end", "\n")
            if icon is not None:
                t.image_create("end", image=icon, padx=5)
                t.insert("end", " ")
            t.insert("end", label, ("header",) if kind == "header" else ())
            if hint:
                t.insert("end", "   " + hint, ("dim",))
            t.tag_add(f"ind{min(indent, 9)}", f"{n}.0", f"{n}.end")
            self.ids.append(rid)
        t.config(state="disabled")
        self.hover_line = None
        self.paint_selection()

    def select(self, rid):
        self.selected = rid
        self.paint_selection()

    def paint_selection(self):
        t = self.text
        t.tag_remove("row_sel", "1.0", "end")
        if self.selected in self.ids:
            n = self.ids.index(self.selected) + 1
            t.tag_add("row_sel", f"{n}.0", f"{n}.end+1c")
            t.see(f"{n}.0")

    def row_at(self, event):
        t = self.text
        idx = t.index(f"@{event.x},{event.y}")
        line = int(idx.split(".")[0])
        info = t.dlineinfo(idx)
        if not info or line > len(self.ids) or event.y > info[1] + info[3]:
            return None
        return self.ids[line - 1]

    def call(self, name, *args):
        fn = self.cb.get(name)
        if fn:
            fn(*args)

    def on_press(self, event):
        rid = self.row_at(event)
        self.pressed = rid
        if rid is not None:
            if not str(rid).startswith("cat:"):
                self.select(rid)
            self.call("on_press", rid, event)
        return "break"

    def on_motion(self, event):
        if self.pressed is not None:
            self.call("on_motion", self.pressed, event)
        return "break"

    def on_release(self, event):
        rid, self.pressed = self.pressed, None
        if rid is not None:
            self.call("on_release", rid, event)
        return "break"

    def on_double(self, event):
        rid = self.row_at(event)
        if rid is not None:
            self.call("on_double", rid)
        return "break"

    def on_context(self, event):
        rid = self.row_at(event)
        if rid is not None:
            self.select(rid)
            self.call("on_context", rid, event)
        return "break"

    def on_hover(self, event):
        line = int(self.text.index(f"@{event.x},{event.y}").split(".")[0])
        if line == self.hover_line:
            return
        self.clear_hover()
        if line <= len(self.ids):
            self.text.tag_add("hover", f"{line}.0", f"{line}.end+1c")
            self.hover_line = line

    def clear_hover(self):
        self.text.tag_remove("hover", "1.0", "end")
        self.hover_line = None


# ===========================================================================
# VISTA / CONTROLADOR: el diseñador (estilo Visual Studio, tema oscuro)
# ===========================================================================
_AUTO = object()   # "calcula tú el contenedor de destino"


class FullTkinterBuilder:
    def __init__(self, root):
        self.root = root
        root.title("Mini Studio Pro")
        root.configure(bg=BG_APP)
        root.geometry("1400x860")
        root.minsize(1000, 620)
        self.fullscreen = False
        self.minimized = False
        self.set_fullscreen(True)        # pantalla completa: sin la barra blanca de Windows

        self.widgets_data = []
        self.widget_items = {}       # control real de Tk -> item del diseñador
        self.item_by_iid = {}        # id en el explorador -> item
        self.selected_widget = None
        self.counter = {}
        self.form_w = 500 + FORM_PAD_W
        self.form_h = 380 + FORM_PAD_H
        self.form_title = "Form1"
        self.form_bg = FORM_BG
        self.project_name = "Form1.py"
        self.dirty = False
        self.collapsed = set()
        self.drag = None
        self.prop_vars = {}
        self._code_job = None
        self._status_job = None
        self.tmpdir = None
        self.icons = build_icons(root)

        self.snap = tk.BooleanVar(value=True)
        self.show_left = tk.BooleanVar(value=True)
        self.show_right = tk.BooleanVar(value=True)
        self.show_output = tk.BooleanVar(value=True)

        root.grid_rowconfigure(2, weight=1)
        root.grid_columnconfigure(0, weight=1)
        self.build_menu()
        self.build_toolbar()
        self.build_body()
        self.build_statusbar()
        self.build_context_menu()
        self.bind_keys()
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            root.bind_all(seq, on_mouse_wheel)

        self.set_form_size(500, 380)
        self.refresh_toolbox()
        self.refresh_explorer()
        self.build_props()
        self.refresh_code()
        self.dirty = False
        self.update_title()
        self.update_status_geometry()
        self.log("Mini Studio Pro listo. Arrastra controles desde el Cuadro de herramientas al formulario.")

    # ------------------------------------------------------------------
    # Menú y barra de herramientas
    # ------------------------------------------------------------------
    def build_menu(self):
        bar = tk.Frame(self.root, bg=BG_APP)
        bar.grid(row=0, column=0, sticky="ew")

        def menu(label, entries):
            mb = tk.Menubutton(bar, text=label, bg=BG_APP, fg=FG, activebackground=BG_HOVER,
                               activeforeground=FG_WHITE, bd=0, padx=10, pady=5, font=UI_FONT)
            mb.pack(side="left")
            m = tk.Menu(mb, tearoff=0, bg=BG_PANEL, fg=FG, activebackground=ACCENT,
                        activeforeground=FG_WHITE, bd=0, relief="flat", font=UI_FONT)
            mb.config(menu=m)
            for e in entries:
                if e is None:
                    m.add_separator()
                elif e[0] == "check":
                    m.add_checkbutton(label=e[1], variable=e[2], command=e[3])
                else:
                    m.add_command(label=e[0], command=e[1], accelerator=e[2] if len(e) > 2 else "")

        menu("Archivo", [
            ("Nuevo", self.new_project, "Ctrl+N"),
            ("Abrir .py…", self.open_project, "Ctrl+O"),
            ("Exportar .py…", self.export_code, "Ctrl+E"),
            None,
            ("Salir", self.close_app, "Alt+F4"),
        ])
        menu("Editar", [
            ("Duplicar", self.duplicate_selected, "Ctrl+D"),
            ("Eliminar", self.delete_selected, "Supr"),
            ("Editar contenido…", self.edit_items),
        ])
        menu("Ver", [
            ("check", "Cuadro de herramientas", self.show_left, lambda: self.toggle_panel("left")),
            ("check", "Explorador y propiedades", self.show_right, lambda: self.toggle_panel("right")),
            ("check", "Salida y código", self.show_output, lambda: self.toggle_panel("output")),
            None,
            ("check", f"Ajustar a la cuadrícula ({GRID_STEP} px)", self.snap, lambda: None),
        ])
        menu("Depurar", [("Iniciar", self.run_preview, "F5")])
        menu("Ayuda", [("Atajos de teclado", self.show_shortcuts), ("Acerca de", self.show_about)])

        # Botones de ventana (a la derecha): minimizar, pantalla completa / ventana, cerrar
        def win_btn(text, command, hover):
            b = tk.Label(bar, text=text, bg=BG_APP, fg=FG, width=5, font=("Segoe UI", 11), cursor="hand2")
            b.pack(side="right", fill="y")
            b.bind("<Enter>", lambda e: b.config(bg=hover, fg=FG_WHITE))
            b.bind("<Leave>", lambda e: b.config(bg=BG_APP, fg=FG))
            b.bind("<Button-1>", lambda e: command())
            return b
        win_btn("✕", self.close_app, "#e81123")
        self.btn_full = win_btn("❐", self.toggle_fullscreen, BG_HOVER)
        win_btn("—", self.minimize_app, BG_HOVER)

    def set_fullscreen(self, value):
        self.fullscreen = value
        try:
            self.root.attributes("-fullscreen", value)
        except tk.TclError:
            if value:
                self.root.state("zoomed")
        if hasattr(self, "btn_full"):
            self.btn_full.config(text="❐" if value else "☐")

    def toggle_fullscreen(self):
        self.set_fullscreen(not self.fullscreen)

    def minimize_app(self):
        # en pantalla completa Windows no minimiza bien: salimos, minimizamos y al volver reactivamos
        self.minimized = self.fullscreen
        if self.fullscreen:
            self.set_fullscreen(False)
        self.root.iconify()
        if self.minimized:
            self.root.bind("<Map>", self.on_restore)

    def on_restore(self, event):
        if event.widget is self.root and self.minimized:
            self.minimized = False
            self.root.unbind("<Map>")
            self.root.after(50, lambda: self.set_fullscreen(True))

    def close_app(self):
        if self.dirty and not messagebox.askyesno("Salir", "Hay cambios sin exportar. ¿Cerrar de todos modos?"):
            return
        self.root.destroy()

    def tool_button(self, parent, text, command, fg=FG):
        b = tk.Label(parent, text=text, bg=BG_HEADER, fg=fg, font=UI_FONT, padx=10, pady=5, cursor="hand2")
        b.bind("<Enter>", lambda e: b.config(bg=BG_HOVER))
        b.bind("<Leave>", lambda e: b.config(bg=BG_HEADER))
        b.bind("<Button-1>", lambda e: command())
        b.pack(side="left", padx=1, pady=2)
        return b

    def build_toolbar(self):
        bar = tk.Frame(self.root, bg=BG_HEADER)
        bar.grid(row=1, column=0, sticky="ew")
        self.tool_button(bar, "Nuevo", self.new_project)
        self.tool_button(bar, "Abrir .py", self.open_project)
        self.tool_button(bar, "Exportar .py", self.export_code)
        tk.Frame(bar, bg=BORDER, width=1).pack(side="left", fill="y", pady=5, padx=4)
        self.tool_button(bar, "Duplicar", self.duplicate_selected)
        self.tool_button(bar, "Eliminar", self.delete_selected)
        tk.Frame(bar, bg=BORDER, width=1).pack(side="left", fill="y", pady=5, padx=4)
        tk.Checkbutton(
            bar, text="Cuadrícula", variable=self.snap, bg=BG_HEADER, fg=FG, selectcolor=BG_FIELD,
            activebackground=BG_HEADER, activeforeground=FG_WHITE, font=UI_FONT, bd=0,
            highlightthickness=0, cursor="hand2"
        ).pack(side="left", padx=6)
        tk.Frame(bar, bg=BORDER, width=1).pack(side="left", fill="y", pady=5, padx=4)
        self.tool_button(bar, "▶ Iniciar", self.run_preview, fg="#4ec9b0")

    # ------------------------------------------------------------------
    # Cuerpo: paneles redimensionables
    # ------------------------------------------------------------------
    def make_panel(self, parent, title):
        frame = tk.Frame(parent, bg=BG_PANEL)
        tk.Label(frame, text=title, bg=BG_HEADER, fg=FG, font=UI_FONT, anchor="w",
                 padx=8, pady=4).pack(fill="x")
        body = tk.Frame(frame, bg=BG_PANEL)
        body.pack(fill="both", expand=True)
        return frame, body

    def new_pane(self, parent, orient):
        return tk.PanedWindow(parent, orient=orient, bg=BORDER, sashwidth=4, bd=0,
                              sashrelief="flat", opaqueresize=True)

    def build_body(self):
        self.main_pane = self.new_pane(self.root, "horizontal")
        self.main_pane.grid(row=2, column=0, sticky="nsew")
        self.center_pane = self.new_pane(self.main_pane, "vertical")
        self.right_pane = self.new_pane(self.main_pane, "vertical")

        # --- Cuadro de herramientas ---
        self.left, body = self.make_panel(self.main_pane, "Cuadro de herramientas")
        self.search = tk.Entry(
            body, bg=BG_FIELD, fg=FG_DIM, insertbackground=FG, relief="flat", font=UI_FONT,
            highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT
        )
        self.search_hint = "Buscar en el Cuadro de herramientas"
        self.search.insert(0, self.search_hint)
        self.search_is_hint = True
        self.search.pack(fill="x", padx=6, pady=6, ipady=3)
        self.search.bind("<FocusIn>", self.search_focus_in)
        self.search.bind("<FocusOut>", self.search_focus_out)
        self.search.bind("<KeyRelease>", lambda e: self.refresh_toolbox())
        self.toolbox = TreeList(
            body, on_press=self.toolbox_press, on_motion=self.toolbox_motion,
            on_release=self.toolbox_release, on_double=self.toolbox_double
        )
        self.toolbox.pack(fill="both", expand=True)

        # --- Zona central: diseñador + salida ---
        self.design_area = tk.Frame(self.center_pane, bg=BG_APP)
        tabs = tk.Frame(self.design_area, bg=BG_HEADER)
        tabs.pack(fill="x")
        self.tab_label = tk.Label(tabs, text="Form1.py [Diseño]", bg=SURFACE_BG, fg=FG_WHITE,
                                  font=UI_FONT_BOLD, padx=14, pady=5)
        self.tab_label.pack(side="left")
        tk.Frame(self.design_area, bg=ACCENT, height=2).pack(fill="x")
        wrap = tk.Frame(self.design_area, bg=SURFACE_BG)
        wrap.pack(fill="both", expand=True)
        wrap.grid_rowconfigure(0, weight=1)
        wrap.grid_columnconfigure(0, weight=1)
        self.surface = tk.Canvas(wrap, bg=SURFACE_BG, highlightthickness=0, takefocus=1)
        vsb = DarkScrollbar(wrap, "vertical", self.surface.yview)
        hsb = DarkScrollbar(wrap, "horizontal", self.surface.xview)
        self.surface.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.surface.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        register_scroll(self.surface)
        self.surface.bind("<Button-1>", lambda e: (self.surface.focus_set(), self.deselect()))
        self.build_form()

        self.output = tk.Frame(self.center_pane, bg=BG_PANEL)
        tabbar = tk.Frame(self.output, bg=BG_HEADER)
        tabbar.pack(fill="x")
        self.out_tabs, self.out_frames, texts = {}, {}, {}
        for key, label, font in (("log", "Salida", UI_FONT), ("code", "Código generado", MONO_FONT)):
            tab = tk.Label(tabbar, text=label, bg=BG_HEADER, fg=FG, font=UI_FONT, padx=12, pady=4, cursor="hand2")
            tab.pack(side="left")
            tab.bind("<Button-1>", lambda e, k=key: self.show_output_tab(k))
            self.out_tabs[key] = tab
            frame = tk.Frame(self.output, bg=BG_PANEL)
            text = tk.Text(frame, bg=BG_PANEL, fg=FG, bd=0, highlightthickness=0, wrap="none", font=font,
                           state="disabled", padx=8, pady=4, selectbackground=BG_SELECT)
            sb = DarkScrollbar(frame, command=text.yview)
            text.configure(yscrollcommand=sb.set)
            text.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")
            register_scroll(text)
            self.out_frames[key], texts[key] = frame, text
        self.log_text, self.code_text = texts["log"], texts["code"]
        self.log_text.tag_configure("warn", foreground="#d7ba7d")
        self.log_text.tag_configure("err", foreground="#f48771")
        self.log_text.tag_configure("dim", foreground=FG_DIM)
        for tag, color in (("kw", "#569cd6"), ("num", "#b5cea8"), ("str", "#ce9178"), ("cmt", "#6a9955")):
            self.code_text.tag_configure(tag, foreground=color)
        self.show_output_tab("log")

        self.center_pane.add(self.design_area, minsize=200, stretch="always")
        self.center_pane.add(self.output, height=190, minsize=70, stretch="never")

        # --- Derecha: explorador + propiedades ---
        self.explorer_panel, ebody = self.make_panel(self.right_pane, "Explorador de controles")
        self.explorer = TreeList(
            ebody, on_press=self.explorer_press, on_context=self.explorer_context,
            on_double=lambda rid: self.edit_items()
        )
        self.explorer.pack(fill="both", expand=True)
        self.props_panel, pbody = self.make_panel(self.right_pane, "Propiedades")
        self.props_title = tk.Label(pbody, text="", bg=BG_PANEL, fg=FG_WHITE, font=UI_FONT_BOLD,
                                    anchor="w", padx=8, pady=4)
        self.props_title.pack(fill="x")
        desc = tk.Frame(pbody, bg=BG_HEADER)
        desc.pack(side="bottom", fill="x")
        self.desc_title = tk.Label(desc, text="", bg=BG_HEADER, fg=FG_WHITE, font=UI_FONT_BOLD, anchor="w", padx=8)
        self.desc_title.pack(fill="x", pady=(4, 0))
        self.desc_text = tk.Label(desc, text="", bg=BG_HEADER, fg=FG, font=UI_FONT, anchor="nw",
                                  justify="left", wraplength=260, padx=8, height=3)
        self.desc_text.pack(fill="x", pady=(0, 4))
        grid = tk.Frame(pbody, bg=BG_PANEL)
        grid.pack(fill="both", expand=True)
        self.props_canvas = tk.Canvas(grid, bg=BG_PANEL, highlightthickness=0)
        psb = DarkScrollbar(grid, command=self.props_canvas.yview)
        self.props_canvas.configure(yscrollcommand=psb.set)
        self.props_canvas.pack(side="left", fill="both", expand=True)
        psb.pack(side="right", fill="y")
        self.props_inner = tk.Frame(self.props_canvas, bg=BG_PANEL)
        win = self.props_canvas.create_window(0, 0, window=self.props_inner, anchor="nw")
        self.props_inner.bind("<Configure>", lambda e: self.props_canvas.configure(
            scrollregion=self.props_canvas.bbox("all")))
        self.props_canvas.bind("<Configure>", lambda e: self.props_canvas.itemconfigure(win, width=e.width))
        register_scroll(self.props_canvas)
        self.right_pane.add(self.explorer_panel, height=230, minsize=90, stretch="never")
        self.right_pane.add(self.props_panel, minsize=150, stretch="always")

        self.main_pane.add(self.left, width=250, minsize=170, stretch="never")
        self.main_pane.add(self.center_pane, minsize=400, stretch="always")
        self.main_pane.add(self.right_pane, width=320, minsize=240, stretch="never")

    def show_output_tab(self, key):
        for k, frame in self.out_frames.items():
            if k == key:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
            self.out_tabs[k].config(bg=SURFACE_BG if k == key else BG_HEADER,
                                    fg=FG_WHITE if k == key else FG)

    def toggle_panel(self, which):
        if which == "left":
            if self.show_left.get():
                self.main_pane.add(self.left, before=self.center_pane, width=250, minsize=170, stretch="never")
            else:
                self.main_pane.forget(self.left)
        elif which == "right":
            if self.show_right.get():
                self.main_pane.add(self.right_pane, width=320, minsize=240, stretch="never")
            else:
                self.main_pane.forget(self.right_pane)
        else:
            if self.show_output.get():
                self.center_pane.add(self.output, height=190, minsize=70, stretch="never")
            else:
                self.center_pane.forget(self.output)

    # ------------------------------------------------------------------
    # Barra de estado, registro, título
    # ------------------------------------------------------------------
    def build_statusbar(self):
        bar = tk.Frame(self.root, bg=ACCENT)
        bar.grid(row=3, column=0, sticky="ew")
        self.status_var = tk.StringVar(value="Listo")
        self.pos_var = tk.StringVar()
        self.size_var = tk.StringVar()
        tk.Label(bar, textvariable=self.status_var, bg=ACCENT, fg=FG_WHITE, font=UI_FONT,
                 padx=10, pady=2).pack(side="left")
        tk.Label(bar, textvariable=self.size_var, bg=ACCENT, fg=FG_WHITE, font=UI_FONT,
                 padx=14).pack(side="right")
        tk.Label(bar, textvariable=self.pos_var, bg=ACCENT, fg=FG_WHITE, font=UI_FONT,
                 padx=14).pack(side="right")

    def set_status(self, message, warn=False):
        self.status_var.set(message)
        if warn:
            self.log(message, "warn")
        if self._status_job:
            self.root.after_cancel(self._status_job)
        self._status_job = self.root.after(5000, lambda: self.status_var.set("Listo"))

    def log(self, message, tag=""):
        t = self.log_text
        t.config(state="normal")
        t.insert("end", time.strftime("[%H:%M:%S] "), ("dim",))
        t.insert("end", message + "\n", (tag,) if tag else ())
        t.config(state="disabled")
        t.see("end")

    def update_title(self):
        mark = "*" if self.dirty else ""
        self.tab_label.config(text=f"{self.project_name} [Diseño]{mark}")
        self.root.title(f"{self.project_name}{mark} - Mini Studio Pro")

    def touch(self):
        """Algo cambió en el diseño: marca el proyecto y refresca el código (con retardo)."""
        self.dirty = True
        self.update_title()
        if self._code_job:
            self.root.after_cancel(self._code_job)
        self._code_job = self.root.after(250, self.refresh_code)

    def update_status_geometry(self):
        item = self.selected_widget
        if item:
            self.pos_var.set(f"Posición  {item['x']}, {item['y']}")
            self.size_var.set(f"Tamaño  {item['w']} x {item['h']}")
        else:
            self.pos_var.set("Formulario")
            self.size_var.set(f"Tamaño  {self.form_w - FORM_PAD_W} x {self.form_h - FORM_PAD_H}")

    # ------------------------------------------------------------------
    # Atajos
    # ------------------------------------------------------------------
    def bind_keys(self):
        r = self.root
        r.bind("<Control-n>", lambda e: self.new_project())
        r.bind("<Control-o>", lambda e: self.open_project())
        r.bind("<Control-e>", lambda e: self.export_code())
        r.bind("<Control-d>", lambda e: self.duplicate_selected())
        r.bind("<F5>", lambda e: self.run_preview())
        r.bind("<F11>", lambda e: self.toggle_fullscreen())
        r.bind("<Alt-F4>", lambda e: (self.close_app(), "break")[1])
        r.protocol("WM_DELETE_WINDOW", self.close_app)
        r.bind("<Delete>", self.on_delete_key)
        s = self.surface
        for key, dx, dy in (("Left", -1, 0), ("Right", 1, 0), ("Up", 0, -1), ("Down", 0, 1)):
            s.bind(f"<{key}>", lambda e, dx=dx, dy=dy: self.nudge(dx, dy, 1))
            s.bind(f"<Shift-{key}>", lambda e, dx=dx, dy=dy: self.nudge(dx, dy, 10))
            s.bind(f"<Control-{key}>", lambda e, dx=dx, dy=dy: self.nudge(dx, dy, 1, resize=True))

    def show_shortcuts(self):
        messagebox.showinfo("Atajos de teclado", (
            "Ctrl+N  Nuevo\nCtrl+O  Abrir .py\nCtrl+E  Exportar .py\nCtrl+D  Duplicar\n"
            "Supr  Eliminar\nF5  Iniciar (ejecuta la interfaz)\n\n"
            "Con el formulario enfocado:\nFlechas  mover 1 px   |   Mayús+flechas  mover 10 px\n"
            "Ctrl+flechas  cambiar tamaño 1 px\n\n"
            "Doble clic en un Treeview, Combobox, Listbox o Notebook: editar su contenido."))

    def show_about(self):
        messagebox.showinfo("Acerca de", "Mini Studio Pro\nDiseñador visual de interfaces Tkinter "
                                         "al estilo Visual Studio.")

    # ------------------------------------------------------------------
    # Cuadro de herramientas (buscar, arrastrar y soltar)
    # ------------------------------------------------------------------
    def search_focus_in(self, event=None):
        if self.search_is_hint:
            self.search.delete(0, "end")
            self.search.config(fg=FG)
            self.search_is_hint = False

    def search_focus_out(self, event=None):
        if not self.search.get().strip():
            self.search.delete(0, "end")
            self.search.insert(0, self.search_hint)
            self.search.config(fg=FG_DIM)
            self.search_is_hint = True

    def refresh_toolbox(self):
        query = "" if self.search_is_hint else self.search.get().strip().lower()
        rows = []
        for cat, types in TOOLBOX:
            found = [t for t in types if not query or query in t.lower()
                     or query in DISPLAY_NAME.get(t, "").lower() or query in VS_EQUIV.get(t, "").lower()]
            if not found:
                continue
            closed = cat in self.collapsed and not query
            rows.append((f"cat:{cat}", ("▸ " if closed else "▾ ") + cat, None, 0, "header", ""))
            if not closed:
                for t in found:
                    rows.append((t, DISPLAY_NAME.get(t, t), self.icons[t], 1, "item", VS_EQUIV.get(t, "")))
        self.toolbox.set_rows(rows)

    def toolbox_press(self, rid, event):
        if str(rid).startswith("cat:"):
            cat = rid[4:]
            self.collapsed.symmetric_difference_update({cat})
            self.drag = None
            self.refresh_toolbox()
            return
        self.drag = {"type": rid, "x0": event.x_root, "y0": event.y_root, "ghost": None}

    def toolbox_motion(self, rid, event):
        d = self.drag
        if not d:
            return
        if d["ghost"] is None and abs(event.x_root - d["x0"]) + abs(event.y_root - d["y0"]) > 6:
            ghost = tk.Toplevel(self.root)
            ghost.overrideredirect(True)
            try:
                ghost.attributes("-topmost", True)
                ghost.attributes("-alpha", 0.85)
            except tk.TclError:
                pass
            tk.Label(ghost, text=" " + DISPLAY_NAME.get(d["type"], d["type"]) + " ", image=self.icons[d["type"]],
                     compound="left", bg=ACCENT, fg=FG_WHITE, font=UI_FONT, padx=4, pady=3).pack()
            d["ghost"] = ghost
        if d["ghost"] is not None:
            d["ghost"].geometry(f"+{event.x_root + 14}+{event.y_root + 10}")

    def toolbox_release(self, rid, event):
        d, self.drag = self.drag, None
        if not d or d["ghost"] is None:
            return
        d["ghost"].destroy()
        ok, parent = self.drop_target(event.x_root, event.y_root)
        if not ok:
            return
        host = self.canvas_frame if parent is None else parent["widget"]
        x = self.snap_value(event.x_root - host.winfo_rootx())
        y = self.snap_value(event.y_root - host.winfo_rooty())
        self.add_widget(d["type"], parent, max(0, x), max(0, y))

    def toolbox_double(self, rid):
        if rid in ALL_TYPES:
            self.add_widget(rid)

    def drop_target(self, x_root, y_root):
        """¿Se soltó sobre el formulario? Devuelve (True, contenedor o None si es el formulario)."""
        w = self.root.winfo_containing(x_root, y_root)
        while w is not None:
            if w is self.canvas_frame:
                return True, None
            item = self.widget_items.get(w)
            if item is not None:
                while item is not None and item["type"] not in CONTAINERS:
                    item = item["parent"]
                return True, item
            w = getattr(w, "master", None)
        return False, None

    def snap_value(self, value):
        return round(value / GRID_STEP) * GRID_STEP if self.snap.get() else int(value)

    # ------------------------------------------------------------------
    # Explorador de controles
    # ------------------------------------------------------------------
    def refresh_explorer(self):
        self.item_by_iid = {}
        rows = [("form", self.form_title, self.icons["form"], 0, "item", "Form")]

        def walk(parent, depth):
            for item in self.widgets_data:
                if item["parent"] is parent:
                    iid = str(id(item))
                    self.item_by_iid[iid] = item
                    rows.append((iid, item["name"], self.icons[item["type"]], depth, "item",
                                 DISPLAY_NAME.get(item["type"], item["type"])))
                    walk(item, depth + 1)

        walk(None, 1)
        self.explorer.set_rows(rows)
        sel = self.selected_widget
        self.explorer.select(str(id(sel)) if sel else "form")

    def explorer_press(self, rid, event):
        if rid == "form":
            self.deselect()
        elif rid in self.item_by_iid:
            self.select_widget(self.item_by_iid[rid])

    def explorer_context(self, rid, event):
        if rid in self.item_by_iid:
            self.select_widget(self.item_by_iid[rid])
            self.show_context_menu(event.x_root, event.y_root)

    def build_context_menu(self):
        m = tk.Menu(self.root, tearoff=0, bg=BG_PANEL, fg=FG, activebackground=ACCENT,
                    activeforeground=FG_WHITE, bd=0, font=UI_FONT)
        m.add_command(label="Editar contenido…", command=self.edit_items)
        m.add_command(label="Duplicar", command=self.duplicate_selected, accelerator="Ctrl+D")
        m.add_separator()
        m.add_command(label="Eliminar", command=self.delete_selected, accelerator="Supr")
        self.ctx_menu = m

    def show_context_menu(self, x, y):
        try:
            self.ctx_menu.tk_popup(x, y)
        finally:
            self.ctx_menu.grab_release()

    # ------------------------------------------------------------------
    # Formulario (la "hoja" de diseño) con aspecto de ventana de Windows
    # ------------------------------------------------------------------
    def build_form(self):
        edge, bar_bg = "#5b8fc7", "#dbe8f6"
        self.form_window = tk.Frame(self.surface, bg=edge, bd=0, highlightthickness=1, highlightbackground=edge)
        self.form_win_id = self.surface.create_window(
            24, 24, window=self.form_window, anchor="nw", width=self.form_w, height=self.form_h)
        bar = tk.Frame(self.form_window, bg=bar_bg, height=30)
        bar.pack(side="top", fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, image=self.icons["form"], bg=bar_bg).pack(side="left", padx=(8, 4))
        self.form_title_lbl = tk.Label(bar, text=self.form_title, bg=bar_bg, fg="#1b1b1b", font=UI_FONT, anchor="w")
        self.form_title_lbl.pack(side="left", fill="x", expand=True)
        for text, bg, fg in (("✕", "#c75050", "white"), ("☐", bar_bg, "#1b1b1b"), ("—", bar_bg, "#1b1b1b")):
            tk.Label(bar, text=text, bg=bg, fg=fg, font=UI_FONT, width=4).pack(side="right", fill="y")
        self.canvas_frame = tk.Frame(self.form_window, bg=FORM_BG)
        self.canvas_frame.pack(side="top", fill="both", expand=True)
        for w in (self.canvas_frame, bar, self.form_title_lbl):
            w.bind("<Button-1>", lambda e: (self.surface.focus_set(), self.deselect()))

        # Marco de selección de un control: 4 líneas + 8 manijas blancas (como Visual Studio)
        self.sel_lines = [tk.Frame(self.canvas_frame, bg="#0e70c0") for _ in range(4)]
        self.handles = {}
        for d, cursor in HANDLE_CURSORS.items():
            h = tk.Frame(self.canvas_frame, bg="white", width=HANDLE_SIZE, height=HANDLE_SIZE,
                         highlightthickness=1, highlightbackground="#1b1b1b")
            try:
                h.config(cursor=cursor)
            except tk.TclError:
                h.config(cursor="fleur")
            h.bind("<Button-1>", lambda e: self.start_handle(e))
            h.bind("<B1-Motion>", lambda e, d=d: self.do_handle(e, d))
            self.handles[d] = h

        # Manijas para estirar el formulario
        places = {"e": dict(relx=1.0, rely=0.5, anchor="e"), "s": dict(relx=0.5, rely=1.0, anchor="s"),
                  "se": dict(relx=1.0, rely=1.0, anchor="se")}
        for d, kw in places.items():
            h = tk.Frame(self.form_window, bg="white", width=HANDLE_SIZE, height=HANDLE_SIZE,
                         highlightthickness=1, highlightbackground="#1b1b1b")
            try:
                h.config(cursor=HANDLE_CURSORS[d])
            except tk.TclError:
                h.config(cursor="fleur")
            h.place(**kw)
            h.bind("<Button-1>", self.start_form_handle)
            h.bind("<B1-Motion>", lambda e, d=d: self.do_form_handle(e, d))

    def start_form_handle(self, event):
        self._form_start = (event.x_root, event.y_root, self.form_w, self.form_h)

    def do_form_handle(self, event, direction):
        x0, y0, w0, h0 = self._form_start
        w = w0 - FORM_PAD_W + (event.x_root - x0 if "e" in direction else 0)
        h = h0 - FORM_PAD_H + (event.y_root - y0 if "s" in direction else 0)
        self.set_form_size(self.snap_value(w), self.snap_value(h))

    def set_form_size(self, usable_w, usable_h):
        """Fija el tamaño ÚTIL del formulario (el mismo que se exporta en geometry)."""
        self.form_w = max(200, usable_w + FORM_PAD_W)
        self.form_h = max(150, usable_h + FORM_PAD_H)
        self.surface.itemconfigure(self.form_win_id, width=self.form_w, height=self.form_h)
        self.surface.configure(scrollregion=(0, 0, self.form_w + 60, self.form_h + 60))
        self.update_form_title()
        self.update_status_geometry()
        self.refresh_geometry_props()
        self.touch()

    def update_form_title(self):
        self.form_title_lbl.config(text=self.form_title)

    # ------------------------------------------------------------------
    # Ventana de Propiedades
    # ------------------------------------------------------------------
    @staticmethod
    def P(cat, key, label, kind, get, set_, desc, choices=None):
        return {"cat": cat, "key": key, "label": label, "kind": kind,
                "get": get, "set": set_, "desc": desc, "choices": choices}

    def build_props(self):
        for child in self.props_inner.winfo_children():
            child.destroy()
        self.prop_vars = {}
        item = self.selected_widget
        if item:
            self.props_title.config(text=f"{item['name']}   {class_ref(item['type'])}")
            specs = self.item_specs(item)
        else:
            self.props_title.config(text=f"{self.form_title}   tk.Tk")
            specs = self.form_specs()
        self.desc_title.config(text="")
        self.desc_text.config(text="")
        for cat in ("Apariencia", "Datos", "Diseño"):
            group = [s for s in specs if s["cat"] == cat]
            if not group:
                continue
            tk.Label(self.props_inner, text="▾ " + cat, bg=BG_HEADER, fg=FG_WHITE, font=UI_FONT_BOLD,
                     anchor="w", padx=6, pady=2).pack(fill="x", pady=(4, 2))
            for spec in group:
                self.add_prop_row(spec)
        self.props_canvas.yview_moveto(0)

    def add_prop_row(self, spec):
        row = tk.Frame(self.props_inner, bg=BG_PANEL)
        row.pack(fill="x", pady=1)
        label = tk.Label(row, text=spec["label"], bg=BG_PANEL, fg=FG, font=UI_FONT, anchor="w", width=12, padx=14)
        label.pack(side="left")
        label.bind("<Button-1>", lambda e, s=spec: self.show_desc(s))
        box = tk.Frame(row, bg=BG_PANEL)
        box.pack(side="left", fill="x", expand=True, padx=(0, 8))
        kind = spec["kind"]

        if kind == "button":
            tk.Button(box, text="(Colección)  …", command=spec["set"], bg=BG_FIELD, fg=FG,
                      activebackground=ACCENT, activeforeground=FG_WHITE, relief="flat",
                      font=UI_FONT, anchor="w").pack(fill="x")
            return

        var = tk.StringVar(value=str(spec["get"]()))
        self.prop_vars[spec["key"]] = (var, spec)

        if kind == "choice":
            mb = tk.Menubutton(box, textvariable=var, bg=BG_FIELD, fg=FG, activebackground=ACCENT,
                               activeforeground=FG_WHITE, relief="flat", font=UI_FONT, anchor="w")
            menu = tk.Menu(mb, tearoff=0, bg=BG_PANEL, fg=FG, activebackground=ACCENT,
                           activeforeground=FG_WHITE, font=UI_FONT)
            for choice in spec["choices"]:
                menu.add_command(label=choice, command=lambda c=choice: (var.set(c), self.commit_prop(spec, var)))
            mb.config(menu=menu)
            mb.pack(fill="x")
            return

        swatch = None
        if kind == "color":
            swatch = tk.Label(box, width=2, bg=self.safe_color(var.get()), highlightthickness=1,
                              highlightbackground=BORDER)
            swatch.pack(side="left", padx=(0, 4), fill="y", pady=1)
        entry = tk.Entry(box, textvariable=var, bg=BG_FIELD, fg=FG, insertbackground=FG, relief="flat",
                         font=UI_FONT, highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT)
        entry.pack(side="left", fill="x", expand=True, ipady=2)
        entry.bind("<FocusIn>", lambda e, s=spec: self.show_desc(s))
        if kind in ("text", "int"):
            entry.bind("<KeyRelease>", lambda e: self.commit_prop(spec, var, swatch))
        else:  # color y fuente: se aplican al pulsar Enter o salir de la caja
            entry.bind("<Return>", lambda e: self.commit_prop(spec, var, swatch))
            entry.bind("<FocusOut>", lambda e: self.commit_prop(spec, var, swatch))
        if kind == "color":
            pick = tk.Label(box, text="…", bg=BG_FIELD, fg=FG, padx=6, cursor="hand2")
            pick.pack(side="left", padx=(4, 0), fill="y")
            pick.bind("<Button-1>", lambda e: self.pick_color_for(spec, var, swatch))

    def safe_color(self, value):
        try:
            self.root.winfo_rgb(value)
            return value
        except tk.TclError:
            return BG_FIELD

    def commit_prop(self, spec, var, swatch=None):
        error = spec["set"](var.get())
        if swatch is not None:
            swatch.config(bg=self.safe_color(var.get()))
        if error:
            self.set_status(error, warn=True)

    def pick_color_for(self, spec, var, swatch):
        try:
            color = colorchooser.askcolor(color=var.get(), title=spec["label"])[1]
        except tk.TclError:
            color = colorchooser.askcolor(title=spec["label"])[1]
        if color:
            var.set(color)
            self.commit_prop(spec, var, swatch)

    def show_desc(self, spec):
        self.desc_title.config(text=spec["label"])
        self.desc_text.config(text=spec["desc"])

    def refresh_geometry_props(self):
        for key in ("x", "y", "w", "h"):
            if key in self.prop_vars:
                var, spec = self.prop_vars[key]
                var.set(str(spec["get"]()))

    def item_specs(self, item):
        t, w, P = item["type"], item["widget"], self.P
        is_ttk = t in TTK_WIDGETS
        text_like = t in TEXT_WIDGETS or t in ENTRY_TYPES | TEXT_BOX_TYPES | {"Combobox"}
        font_like = t in TEXT_WIDGETS or t in ENTRY_TYPES | TEXT_BOX_TYPES | {"Listbox", "Spinbox", "Reloj"}
        fg_like = font_like or t == "Scale"

        def cget(option):
            try:
                return str(w.cget(option))
            except tk.TclError:
                return ""

        specs = [P("Diseño", "name", "(Name)", "text", lambda: item["name"],
                   lambda v: self.set_item_name(item, v), "Nombre de la variable de este control en el código.")]
        if text_like:
            specs.append(P("Apariencia", "text", "Text", "text", lambda: item["text"],
                           lambda v: self.set_item_text(item, v), "Texto asociado al control."))
        if not is_ttk:
            specs.append(P("Apariencia", "bg", "BackColor", "color", lambda: item["bg"] or cget("bg"),
                           lambda v: self.set_item_option(item, "bg", v), "Color de fondo (bg). Acepta #rrggbb o nombres."))
            if fg_like:
                specs.append(P("Apariencia", "fg", "ForeColor", "color",
                               lambda: item["extra"].get("fg") or cget("fg"),
                               lambda v: self.set_item_option(item, "fg", v), "Color del texto (fg)."))
            if font_like:
                specs.append(P("Apariencia", "font", "Font", "font",
                               lambda: self.font_text(item["extra"].get("font") or cget("font")),
                               lambda v: self.set_item_font(item, v),
                               "Fuente: Familia, tamaño, estilo.  Ej: Arial, 12, bold"))
            specs.append(P("Apariencia", "relief", "Relief", "choice",
                           lambda: item["extra"].get("relief") or cget("relief"),
                           lambda v: self.set_item_option(item, "relief", v), "Estilo del borde.", RELIEFS))
        if t in ("Reloj", "SelectorFecha"):
            hint = "Formato de la hora (strftime): %H:%M:%S, %I:%M %p..." if t == "Reloj" else \
                   "Formato de la fecha (strftime): %d/%m/%Y, %Y-%m-%d..."
            specs.append(P("Datos", "formato", "Format", "text",
                           lambda: item["extra"].get("formato", DEFAULT_EXTRA[t]["formato"]),
                           lambda v: self.set_item_format(item, v), hint))
        if t in EDITABLE_TYPES:
            specs.append(P("Datos", "items", "Items", "button", None, self.edit_items,
                           "Columnas y filas (Treeview), valores (Combobox, Listbox) o pestañas (Notebook)."))
        for key, label, desc in (("x", "X", "Posición horizontal dentro del contenedor (px)."),
                                 ("y", "Y", "Posición vertical dentro del contenedor (px)."),
                                 ("w", "Width", "Ancho en píxeles."), ("h", "Height", "Alto en píxeles.")):
            specs.append(P("Diseño", key, label, "int", lambda k=key: item[k],
                           lambda v, k=key: self.set_item_geom(item, k, v), desc))
        return specs

    def form_specs(self):
        P = self.P
        return [
            P("Apariencia", "text", "Text", "text", lambda: self.form_title, self.set_form_title,
              "Título de la ventana."),
            P("Apariencia", "bg", "BackColor", "color", lambda: self.form_bg, self.set_form_bg,
              "Color de fondo de la ventana."),
            P("Diseño", "w", "Width", "int", lambda: self.form_w - FORM_PAD_W,
              lambda v: self.set_form_dim("w", v), "Ancho útil de la ventana (px)."),
            P("Diseño", "h", "Height", "int", lambda: self.form_h - FORM_PAD_H,
              lambda v: self.set_form_dim("h", v), "Alto útil de la ventana (px)."),
        ]

    # ---- setters de propiedades (devuelven un mensaje si algo falla) ----
    def set_item_name(self, item, value):
        item["name"] = value.strip()
        self.props_title.config(text=f"{item['name']}   {class_ref(item['type'])}")
        self.refresh_explorer()
        self.touch()

    def set_item_text(self, item, value):
        item["text"] = value
        self.apply_text(item)
        self.touch()

    def set_item_option(self, item, option, value):
        value = value.strip()
        if not value:
            return f"Escribe un valor para {option}."
        try:
            item["widget"].config(**{option: value})
        except tk.TclError:
            return f"Valor no válido para «{option}»."
        if option == "bg":
            item["bg"] = value
        else:
            item["extra"][option] = value
        self.touch()

    def set_item_format(self, item, value):
        if not value.strip():
            return "Escribe un formato."
        try:
            time.strftime(value)
            item["widget"].config(formato=value)
        except (ValueError, tk.TclError):
            return "Formato no válido."
        item["extra"]["formato"] = value
        self.touch()

    @staticmethod
    def font_text(font):
        if isinstance(font, (tuple, list)):
            return ", ".join(str(p) for p in font)
        return str(font)

    @staticmethod
    def parse_font(text):
        parts = [p.strip() for p in text.split(",") if p.strip()] if "," in text else text.split()
        if not parts:
            return None
        size, style = None, []
        for p in parts[1:]:
            if p.lstrip("-").isdigit():
                size = int(p)
            else:
                style.append(p)
        font = [parts[0]]
        if size is not None or style:
            font.append(size if size is not None else 9)
        if style:
            font.append(" ".join(style))
        return tuple(font)

    def set_item_font(self, item, value):
        font = self.parse_font(value)
        try:
            item["widget"].config(font=font if font else "TkDefaultFont")
        except tk.TclError:
            return "Fuente no válida. Usa:  Familia, tamaño, estilo"
        if font:
            item["extra"]["font"] = font
        else:
            item["extra"].pop("font", None)
        self.touch()

    def set_item_geom(self, item, key, value):
        value = value.strip()
        if not value.isdigit() or (key in ("w", "h") and int(value) < 1):
            return None
        item[key] = int(value)
        self.apply_geometry(item)
        self.update_selection_box()
        self.update_status_geometry()

    def set_form_title(self, value):
        self.form_title = value or "Form1"
        self.update_form_title()
        self.refresh_explorer()
        self.touch()

    def set_form_bg(self, value):
        value = value.strip()
        try:
            self.canvas_frame.config(bg=value)
        except tk.TclError:
            return "Color no válido."
        self.form_bg = value
        self.touch()

    def set_form_dim(self, key, value):
        value = value.strip()
        if not value.isdigit() or int(value) < 100:
            return None
        w, h = self.form_w - FORM_PAD_W, self.form_h - FORM_PAD_H
        self.set_form_size(int(value) if key == "w" else w, int(value) if key == "h" else h)

    # ------------------------------------------------------------------
    # Crear controles
    # ------------------------------------------------------------------
    def target_parent_item(self):
        """Contenedor donde caerá el próximo control (None = el formulario)."""
        sel = self.selected_widget
        if sel is None:
            return None
        return sel if sel["type"] in CONTAINERS else sel["parent"]

    def create_widget(self, w_type, p, styled=True):
        """Crea el control real de Tk. Devuelve (widget, texto_inicial).

        styled=True  -> aspecto "de diseñador" para controles nuevos (bordes, tamaños de ejemplo).
        styled=False -> controles tal como los crearía tu código (proyectos abiertos y duplicados).
        """
        text = w_type
        if w_type == "Label":
            widget = tk.Label(p, text=text, bg=FORM_BG)
        elif w_type == "Button":
            widget = tk.Button(p, text=text)
        elif w_type == "Entry":
            widget, text = tk.Entry(p), ""
        elif w_type == "Text":
            widget, text = (tk.Text(p, width=20, height=4) if styled else tk.Text(p)), ""
        elif w_type == "Checkbutton":
            widget = tk.Checkbutton(p, text=text, bg=FORM_BG)
        elif w_type == "Radiobutton":
            widget = tk.Radiobutton(p, text=text, bg=FORM_BG)
        elif w_type == "Listbox":
            widget, text = (tk.Listbox(p, height=4) if styled else tk.Listbox(p)), ""
        elif w_type == "Scale":
            widget = tk.Scale(p, from_=0, to=100, orient="horizontal") if styled else tk.Scale(p)
            text = ""
        elif w_type == "Spinbox":
            widget = tk.Spinbox(p, from_=0, to=10) if styled else tk.Spinbox(p)
            text = ""
        elif w_type == "Frame":
            widget = (tk.Frame(p, width=120, height=80, bg="#dcdde1", bd=1, relief="solid")
                      if styled else tk.Frame(p))
            text = ""
        elif w_type == "LabelFrame":
            widget = tk.LabelFrame(p, text="GroupBox", width=140, height=90, bg=FORM_BG)
            text = "GroupBox"
        elif w_type == "Canvas":
            widget = (tk.Canvas(p, width=120, height=80, bg="white", bd=1, relief="solid")
                      if styled else tk.Canvas(p))
            text = ""
        elif w_type == "Message":
            widget = tk.Message(p, text="Mensaje multilínea", width=120, bg=FORM_BG)
            text = "Mensaje multilínea"
        elif w_type == "Scrollbar":
            widget, text = tk.Scrollbar(p, orient="vertical"), ""
        elif w_type == "ScrolledText":
            widget, text = (scrolledtext.ScrolledText(p, width=20, height=4) if styled
                            else scrolledtext.ScrolledText(p)), ""
        elif w_type == "Menubutton":
            widget = tk.Menubutton(p, text="Menú", relief="raised")
            text = "Menú"
        elif w_type == "PanedWindow":
            widget = tk.PanedWindow(p, bd=2, relief="sunken", bg=FORM_BG) if styled else tk.PanedWindow(p)
            text = ""
        elif w_type in CUSTOM_TYPES:
            widget, text = CUSTOM_CLASSES[w_type](p), ""
        elif w_type in TTK_THEMED:
            cls, opts = getattr(ttk, TTK_THEMED[w_type]), {}
            if w_type in ("TButton", "TLabel", "TCheckbutton", "TRadiobutton"):
                text = opts["text"] = w_type[1:]
            elif w_type == "TLabelframe":
                text = opts["text"] = "GroupBox"
            elif styled and w_type in DEFAULT_EXTRA:
                opts.update(DEFAULT_EXTRA[w_type])
            elif w_type == "TScale" and styled:
                opts.update(from_=0, to=100)
            widget, text = cls(p, **opts), (text if opts.get("text") else "")
        elif w_type == "Treeview":
            widget = ttk.Treeview(p, show="headings", height=4) if styled else ttk.Treeview(p, show="headings")
            text = ""
        elif w_type == "Combobox":
            widget, text = ttk.Combobox(p), COMBO_VALUES[0]
        elif w_type == "Notebook":
            widget, text = ttk.Notebook(p), ""
        elif w_type == "Progressbar":
            widget = ttk.Progressbar(p, orient="horizontal", value=50) if styled else ttk.Progressbar(p)
            text = ""
        elif w_type == "Separator":
            widget, text = ttk.Separator(p, orient="horizontal"), ""
        else:
            raise ValueError(f"Tipo desconocido: {w_type}")
        return widget, text

    def create_item(self, w_type, parent_item, name, x=None, y=None, w=None, h=None,
                    text=None, data=None, bg="", extra=None, size_opts=None, imported=False):
        """Crea el control real + su registro en widgets_data (lo usan agregar, abrir .py y duplicar)."""
        parent_widget = self.canvas_frame if parent_item is None else parent_item["widget"]
        widget, default_text = self.create_widget(w_type, parent_widget, styled=not imported)

        item = {
            "widget": widget, "type": w_type, "name": name,
            "text": default_text if text is None else text,
            "x": x or 0, "y": y or 0, "w": 0, "h": 0, "parent": parent_item,
            "bg": "" if imported else {"Frame": "#dcdde1", "Canvas": "white"}.get(w_type, ""),
            "data": default_data(w_type, styled=not imported),
            "extra": {} if imported else dict(DEFAULT_EXTRA.get(w_type, {})),
        }
        if data:
            item["data"].update(data)
        self.apply_data(item)
        self.apply_text(item)

        if imported:
            for key, value in (extra or {}).items():
                try:
                    widget.config(**{key: value})
                    item["extra"][key] = value
                except tk.TclError:
                    pass                      # opción que Tk no acepta en este control: se descarta
            if bg:
                try:
                    widget.config(bg=bg)
                    item["bg"] = bg
                except tk.TclError:
                    pass                      # los controles ttk no aceptan bg
            for opt, number in (size_opts or {}).items():
                if number:
                    try:
                        widget.config(**{opt: number})
                    except tk.TclError:
                        pass

        # Medimos el tamaño natural para los que no traen tamaño propio
        widget.place(x=item["x"], y=item["y"])
        self.root.update_idletasks()
        nat_w, nat_h = DEFAULT_SIZE.get(w_type) or (widget.winfo_reqwidth(), widget.winfo_reqheight())
        if w_type in CONTAINERS | {"Canvas"}:
            nat_w = nat_w if nat_w >= 8 else 120
            nat_h = nat_h if nat_h >= 8 else 80
        item["w"] = w if w else nat_w
        item["h"] = h if h else nat_h
        self.apply_geometry(item)

        self.widgets_data.append(item)
        self.widget_items[widget] = item
        self.bind_design_events(widget, item)
        return item

    def bind_design_events(self, widget, item):
        """Clic, arrastre y menú contextual en el control y en sus hijos internos (calendario, ScrolledText...)."""
        nested = item["type"] in CUSTOM_TYPES or item["type"] == "ScrolledText"
        todo = [widget]
        item["_inner"] = []
        while todo:
            w = todo.pop()
            w.bind("<Button-1>", lambda e, i=item: self.on_press(e, i))
            w.bind("<B1-Motion>", lambda e, i=item: self.on_drag(e, i))
            w.bind("<Double-Button-1>", lambda e, i=item: self.on_double(e, i))
            w.bind("<Button-3>", lambda e, i=item: self.on_context(e, i))
            if w is not widget:
                self.widget_items[w] = item
                item["_inner"].append(w)
            if nested:
                todo.extend(w.winfo_children())

    def forget_widget(self, item):
        self.widget_items.pop(item["widget"], None)
        for w in item.get("_inner", []):
            self.widget_items.pop(w, None)

    def add_widget(self, w_type, parent_item=_AUTO, x=None, y=None):
        if parent_item is _AUTO:
            parent_item = self.target_parent_item()
        self.counter[w_type] = self.counter.get(w_type, 0) + 1
        name = f"{w_type.lower()}_{self.counter[w_type]}"
        if x is None:   # clic doble en el cuadro de herramientas: escalonamos la posición
            offset = (sum(1 for i in self.widgets_data if i["parent"] is parent_item) % 10) * 16
            x = 24 + offset
            y = (24 if parent_item is None else 22) + offset
        item = self.create_item(w_type, parent_item, name, x=x, y=y)
        self.refresh_explorer()
        self.select_widget(item)
        where = "el formulario" if parent_item is None else parent_item["name"]
        self.log(f"Control agregado: {name} ({w_type}) en {where}.")

    def apply_geometry(self, item):
        """Aplica x, y, ancho y alto (en píxeles) al control real."""
        w = item["widget"]
        w.place_configure(x=item["x"], y=item["y"], width=item["w"], height=item["h"])
        if item["type"] == "Message":
            w.config(width=item["w"])  # el ancho de Message define dónde corta el texto
        self.touch()

    def apply_text(self, item):
        w, t, text = item["widget"], item["type"], item["text"]
        try:
            if t in TEXT_WIDGETS:
                w.config(text=text)
            elif t in ENTRY_TYPES:
                w.delete(0, tk.END)
                w.insert(0, text)
            elif t in TEXT_BOX_TYPES:
                w.delete("1.0", tk.END)
                w.insert("1.0", text)
            elif t == "Combobox":
                w.set(text)
        except tk.TclError:
            pass

    def apply_data(self, item):
        """Vuelca columnas, filas, valores o pestañas (item['data']) en el control real."""
        w, t, data = item["widget"], item["type"], item["data"]
        if t == "Treeview":
            cols = data.get("columns", [])
            ids = [f"c{i}" for i in range(1, len(cols) + 1)]
            for child in w.get_children():
                w.delete(child)
            w.configure(columns=ids, show="headings")
            for cid, head in zip(ids, cols):
                w.heading(cid, text=head)
                w.column(cid, width=80)
            for row in data.get("rows", []):
                w.insert("", tk.END, values=(list(row) + [""] * len(ids))[:len(ids)])
        elif t == "Combobox":
            w.configure(values=data.get("values", []))
        elif t == "Listbox":
            w.delete(0, tk.END)
            for value in data.get("values", []):
                w.insert(tk.END, value)
        elif t == "Notebook":
            names = data.get("tabs", [])
            tabs = list(w.tabs())
            for i, name in enumerate(names):
                if i < len(tabs):
                    w.tab(tabs[i], text=name)
                else:
                    w.add(tk.Frame(w), text=name)
            for tab_id in tabs[len(names):]:
                frame = w.nametowidget(tab_id)
                w.forget(tab_id)
                frame.destroy()

    # ------------------------------------------------------------------
    # Selección, arrastre y redimensionado
    # ------------------------------------------------------------------
    def on_press(self, event, item):
        self.surface.focus_set()
        self.select_widget(item)
        item["_press"] = (event.x_root, event.y_root, item["x"], item["y"])
        return "break"   # que el control no reaccione como en la app final (foco, deslizar...)

    def on_drag(self, event, item):
        if "_press" not in item:
            return "break"
        px, py, ox, oy = item["_press"]
        item["x"] = max(0, self.snap_value(ox + event.x_root - px))
        item["y"] = max(0, self.snap_value(oy + event.y_root - py))
        self.apply_geometry(item)
        self.update_selection_box()
        self.refresh_geometry_props()
        self.update_status_geometry()
        return "break"

    def on_double(self, event, item):
        self.select_widget(item)
        if item["type"] in EDITABLE_TYPES:
            self.edit_items()
        return "break"

    def on_context(self, event, item):
        self.surface.focus_set()
        self.select_widget(item)
        self.show_context_menu(event.x_root, event.y_root)
        return "break"

    def start_handle(self, event):
        item = self.selected_widget
        if item:
            item["_resize"] = (event.x_root, event.y_root, item["x"], item["y"], item["w"], item["h"])

    def do_handle(self, event, direction):
        item = self.selected_widget
        if not item or "_resize" not in item:
            return
        px, py, x, y, w, h = item["_resize"]
        dx, dy = event.x_root - px, event.y_root - py
        min_w, min_h = 8, (1 if item["type"] == "Separator" else 8)

        nx, ny, nw, nh = x, y, w, h
        if "e" in direction:
            nw = w + dx
        if "s" in direction:
            nh = h + dy
        if "w" in direction:
            nw, nx = w - dx, x + dx
        if "n" in direction:
            nh, ny = h - dy, y + dy
        nx, ny, nw, nh = (self.snap_value(v) for v in (nx, ny, nw, nh))

        if nw < min_w:   # tamaño mínimo: el borde opuesto se queda quieto
            nx = x + w - min_w if "w" in direction else nx
            nw = min_w
        if nh < min_h:
            ny = y + h - min_h if "n" in direction else ny
            nh = min_h
        if nx < 0:       # no salirse por la izquierda / arriba del contenedor
            nw, nx = nw + nx, 0
        if ny < 0:
            nh, ny = nh + ny, 0

        item.update(x=nx, y=ny, w=nw, h=nh)
        self.apply_geometry(item)
        self.update_selection_box()
        self.refresh_geometry_props()
        self.update_status_geometry()

    def nudge(self, dx, dy, step, resize=False):
        item = self.selected_widget
        if not item:
            return "break"
        if resize:
            item["w"] = max(8, item["w"] + dx * step)
            item["h"] = max(1, item["h"] + dy * step)
        else:
            item["x"] = max(0, item["x"] + dx * step)
            item["y"] = max(0, item["y"] + dy * step)
        self.apply_geometry(item)
        self.update_selection_box()
        self.refresh_geometry_props()
        self.update_status_geometry()
        return "break"

    def select_widget(self, item):
        self.selected_widget = item
        self.build_props()
        self.update_selection_box()
        self.update_status_geometry()
        self.explorer.select(str(id(item)))

    def deselect(self, event=None):
        self.selected_widget = None
        self.build_props()
        self.update_selection_box()
        self.update_status_geometry()
        self.explorer.select("form")

    def update_selection_box(self):
        """Borde azul y 8 manijas blancas alrededor del control seleccionado."""
        item = self.selected_widget
        if not item:
            for line in self.sel_lines:
                line.place_forget()
            for h in self.handles.values():
                h.place_forget()
            return
        self.root.update_idletasks()
        w = item["widget"]
        # Posición absoluta dentro del formulario (sirve también para hijos de un contenedor)
        ax = w.winfo_rootx() - self.canvas_frame.winfo_rootx()
        ay = w.winfo_rooty() - self.canvas_frame.winfo_rooty()
        cw, ch = item["w"], item["h"]
        top, bottom, left, right = self.sel_lines
        top.place(x=ax - 1, y=ay - 1, width=cw + 2, height=1)
        bottom.place(x=ax - 1, y=ay + ch, width=cw + 2, height=1)
        left.place(x=ax - 1, y=ay - 1, width=1, height=ch + 2)
        right.place(x=ax + cw, y=ay - 1, width=1, height=ch + 2)
        xs = {"w": ax, "": ax + cw // 2, "e": ax + cw}
        ys = {"n": ay, "": ay + ch // 2, "s": ay + ch}
        half = HANDLE_SIZE // 2
        for d, handle in self.handles.items():
            cx = xs["w"] if "w" in d else xs["e"] if "e" in d else xs[""]
            cy = ys["n"] if "n" in d else ys["s"] if "s" in d else ys[""]
            handle.place(x=cx - half, y=cy - half, width=HANDLE_SIZE, height=HANDLE_SIZE)
        for widget in self.sel_lines + list(self.handles.values()):
            widget.lift()

    # ------------------------------------------------------------------
    # Eliminar y duplicar
    # ------------------------------------------------------------------
    def descendants(self, item):
        result = []
        for child in self.widgets_data:
            if child["parent"] is item:
                result.append(child)
                result.extend(self.descendants(child))
        return result

    def delete_selected(self):
        item = self.selected_widget
        if not item:
            self.set_status("Selecciona primero un control.")
            return
        for gone in [item] + self.descendants(item):   # Tk destruye también a los hijos
            self.widgets_data.remove(gone)
            self.forget_widget(gone)
        item["widget"].destroy()
        self.log(f"Control eliminado: {item['name']}.")
        self.deselect()
        self.refresh_explorer()
        self.touch()

    def on_delete_key(self, event):
        # Si estás escribiendo en una caja de texto, Supr borra letras, no controles
        if isinstance(self.root.focus_get(), (tk.Entry, tk.Text, tk.Spinbox, ttk.Entry, ttk.Combobox)):
            return
        self.delete_selected()

    def free_name(self, base):
        names = {i["name"] for i in self.widgets_data}
        candidate, n = f"{base}_copia", 1
        while candidate in names:
            n += 1
            candidate = f"{base}_copia{n}"
        return candidate

    def clone(self, item, parent, dx=0, dy=0):
        new = self.create_item(
            item["type"], parent, self.free_name(item["name"]), x=item["x"] + dx, y=item["y"] + dy,
            w=item["w"], h=item["h"], text=item["text"], data=copy.deepcopy(item["data"]),
            bg=item["bg"], extra=dict(item["extra"]), imported=True,
        )
        for child in [c for c in self.widgets_data if c["parent"] is item]:
            self.clone(child, new)
        return new

    def duplicate_selected(self):
        item = self.selected_widget
        if not item:
            self.set_status("Selecciona primero un control.")
            return
        new = self.clone(item, item["parent"], 12, 12)
        self.refresh_explorer()
        self.select_widget(new)
        self.log(f"Control duplicado: {new['name']}.")

    # ------------------------------------------------------------------
    # Editar columnas / filas / valores / pestañas
    # ------------------------------------------------------------------
    @staticmethod
    def text_lines(text_widget):
        return [ln.strip() for ln in text_widget.get("1.0", tk.END).splitlines() if ln.strip()]

    def edit_items(self):
        item = self.selected_widget
        if not item:
            self.set_status("Selecciona primero un control.")
            return
        t, data = item["type"], item["data"]
        if t not in EDITABLE_TYPES:
            self.set_status("Este control no tiene lista de elementos (Treeview, Combobox, Listbox, Notebook).")
            return

        dlg = tk.Toplevel(self.root)
        dlg.title(f"Editar {t}: {item['name']}")
        dlg.configure(bg=BG_PANEL, padx=14, pady=12)
        dlg.transient(self.root)
        dlg.geometry(f"+{self.root.winfo_rootx() + 280}+{self.root.winfo_rooty() + 140}")
        boxes = {}

        def add_box(key, label, lines, height):
            tk.Label(dlg, text=label, bg=BG_PANEL, fg=FG, font=UI_FONT, anchor="w").pack(fill="x")
            box = tk.Text(dlg, width=52, height=height, bg=BG_FIELD, fg=FG, insertbackground=FG,
                          relief="flat", font=MONO_FONT, highlightthickness=1,
                          highlightbackground=BORDER, highlightcolor=ACCENT)
            box.insert("1.0", "\n".join(lines))
            box.pack(fill="x", pady=(2, 10))
            boxes[key] = box

        if t == "Treeview":
            add_box("cols", "Nombres de las columnas (una por línea):", data["columns"], 4)
            add_box("rows", "Filas (una por línea, celdas separadas por ;):",
                    [";".join(row) for row in data["rows"]], 8)
        elif t == "Notebook":
            add_box("tabs", "Nombres de las pestañas (una por línea):", data["tabs"], 5)
        else:
            add_box("values", "Valores (uno por línea):", data["values"], 8)

        def accept():
            if t == "Treeview":
                cols = self.text_lines(boxes["cols"])
                if not cols:
                    messagebox.showwarning("Editar contenido", "Pon al menos una columna.", parent=dlg)
                    return
                rows = [([c.strip() for c in line.split(";")] + [""] * len(cols))[:len(cols)]
                        for line in self.text_lines(boxes["rows"])]
                data["columns"], data["rows"] = cols, rows
            elif t == "Notebook":
                tabs = self.text_lines(boxes["tabs"])
                if not tabs:
                    messagebox.showwarning("Editar contenido", "Pon al menos una pestaña.", parent=dlg)
                    return
                data["tabs"] = tabs
            else:
                data["values"] = self.text_lines(boxes["values"])
            self.apply_data(item)
            self.touch()
            dlg.destroy()

        buttons = tk.Frame(dlg, bg=BG_PANEL)
        buttons.pack(fill="x")
        tk.Button(buttons, text="Aceptar", width=10, command=accept, bg=ACCENT, fg=FG_WHITE,
                  activebackground="#1c97ea", activeforeground=FG_WHITE, relief="flat").pack(side="right", padx=(6, 0))
        tk.Button(buttons, text="Cancelar", width=10, command=dlg.destroy, bg=BG_FIELD, fg=FG,
                  activebackground=BG_HOVER, activeforeground=FG_WHITE, relief="flat").pack(side="right")
        dlg.grab_set()

    # ------------------------------------------------------------------
    # Proyecto: nuevo / abrir un .py de Tkinter
    # ------------------------------------------------------------------
    def clear_project(self):
        self.selected_widget = None
        for item in list(self.widgets_data):
            if item["parent"] is None:
                item["widget"].destroy()
        self.widgets_data.clear()
        self.widget_items.clear()
        self.counter.clear()
        self.form_bg = FORM_BG
        self.canvas_frame.config(bg=FORM_BG)

    def confirm_discard(self):
        if not self.widgets_data:
            return True
        return messagebox.askyesno("Mini Studio Pro", "Se reemplazará el diseño actual.\n¿Continuar?")

    def new_project(self):
        if not self.confirm_discard():
            return
        self.clear_project()
        self.form_title = "Form1"
        self.project_name = "Form1.py"
        self.set_form_size(500, 380)
        self.deselect()
        self.refresh_explorer()
        self.dirty = False
        self.update_title()
        self.log("Proyecto nuevo.")

    def open_project(self):
        path = filedialog.askopenfilename(
            title="Abrir proyecto Tkinter (.py)",
            filetypes=[("Python", "*.py"), ("Todos los archivos", "*.*")]
        )
        if not path or not self.confirm_discard():
            return
        try:
            try:
                with open(path, encoding="utf-8-sig") as f:
                    source = f.read()
            except UnicodeDecodeError:
                with open(path, encoding="latin-1") as f:
                    source = f.read()
            parsed = parse_tk_source(source)
        except SyntaxError as e:
            messagebox.showerror("Abrir proyecto", f"El archivo tiene un error de sintaxis:\n{e}")
            return
        except OSError as e:
            messagebox.showerror("Abrir proyecto", f"No se pudo leer el archivo:\n{e}")
            return
        if not parsed["widgets"]:
            messagebox.showwarning(
                "Abrir proyecto",
                "No encontré controles de Tkinter en este archivo.\n"
                "Busco líneas como  x = tk.Label(...)  o  self.x = ttk.Button(...)."
            )
            return
        try:
            report = self.load_parsed(parsed)
        except Exception as e:  # el código ajeno puede traer cosas inesperadas
            messagebox.showerror("Abrir proyecto", f"No pude cargar el diseño:\n{e!r}")
            return
        self.project_name = os.path.basename(path)
        self.dirty = False
        self.update_title()
        self.log(f"Proyecto abierto: {path}")
        messagebox.showinfo("Proyecto abierto", report)

    def apply_cfg(self, widget, cfg):
        """Reglas del contenedor: columnconfigure(weight=1), pack_propagate(False)..."""
        for method, args, kwargs in cfg:
            try:
                getattr(widget, method)(*args, **kwargs)
            except (tk.TclError, AttributeError, TypeError):
                pass

    def apply_manager(self, item, geom):
        """Le pone al control su pack/grid/place ORIGINAL para que Tk calcule la posición real."""
        w = item["widget"]
        configure = getattr(w, f"{geom['method']}_configure")
        w.place_forget()
        try:
            configure(**geom["opts"])
            return True
        except tk.TclError:
            pass
        good = {}   # alguna opción no la acepta Tk: probamos de una en una y descartamos la mala
        for key, value in geom["opts"].items():
            try:
                configure(**good, **{key: value})
                good[key] = value
            except tk.TclError:
                pass
        if good:
            return True
        try:
            configure()
            return True
        except tk.TclError:
            return False      # p. ej. mezcla de pack y grid en el mismo contenedor

    def load_parsed(self, parsed):
        self.clear_project()
        self.form_bg = parsed["form_bg"] or FORM_BG
        self.canvas_frame.config(bg=self.form_bg)

        # 1) Crear todos los controles reales
        pairs, created = [], {}      # (item, control del parser) / id(control del parser) -> item
        for wd in parsed["widgets"]:
            parent_item = created.get(id(wd["parent"])) if wd["parent"] is not None else None
            item = self.create_item(
                wd["type"], parent_item, wd["name"],
                text=wd["text"] if wd["text"] is not None else "",
                data=wd["data"], bg=wd["bg"], extra=wd["extra"],
                size_opts={"width": wd["opt_w"], "height": wd["opt_h"]},
                imported=True,
            )
            created[id(wd)] = item
            self.counter[wd["type"]] = self.counter.get(wd["type"], 0) + 1
            pairs.append((item, wd))

        # 2) Reglas de los contenedores y gestores reales de Tk
        self.apply_cfg(self.canvas_frame, parsed["form_cfg"])
        for item, wd in pairs:
            self.apply_cfg(item["widget"], wd["cfg"])
        managed, loose = [], []
        for item, wd in sorted((p for p in pairs if p[1]["geom"]), key=lambda p: p[1]["geom"]["seq"]):
            (managed if self.apply_manager(item, wd["geom"]) else loose).append(item)
        loose += [item for item, wd in pairs if not wd["geom"]]
        managed_ids = {id(i) for i in managed}
        uses_pack_grid = any(
            wd["geom"]["method"] != "place" and id(item) in managed_ids and item["parent"] is None
            for item, wd in pairs if wd["geom"]
        )

        # 3) Tamaño del formulario: el del geometry() o, si no hay, el natural que pediría Tk
        self.root.update_idletasks()
        if parsed["size"]:
            self.set_form_size(*parsed["size"])
        else:
            tops = [i["widget"] for i in managed if i["parent"] is None]
            ext_w = max([w.winfo_x() + w.winfo_width() for w in tops] + [0])
            ext_h = max([w.winfo_y() + w.winfo_height() for w in tops] + [0])
            req_w = self.canvas_frame.winfo_reqwidth() if uses_pack_grid else 0
            req_h = self.canvas_frame.winfo_reqheight() if uses_pack_grid else 0
            margin = 0 if uses_pack_grid else 20
            self.set_form_size(max(req_w, ext_w + margin, 300), max(req_h, ext_h + margin, 200))
        self.root.update_idletasks()
        self.root.update_idletasks()

        # 4) Leer las posiciones que calculó Tk y convertirlas a coordenadas (place)
        for item in managed:
            w = item["widget"]
            item["x"], item["y"] = w.winfo_x(), w.winfo_y()
            item["w"] = w.winfo_width() if w.winfo_width() > 1 else w.winfo_reqwidth()
            item["h"] = w.winfo_height() if w.winfo_height() > 1 else w.winfo_reqheight()
        for item in managed:
            w = item["widget"]
            w.pack_forget()
            w.grid_forget()
            w.place_forget()
            self.apply_geometry(item)

        # 5) Los que no traían geometría (o mezclaban pack con grid): los apilamos a la izquierda
        cursor = {}
        for item in loose:
            key = id(item["parent"]) if item["parent"] is not None else 0
            base = 22 if item["parent"] is not None and item["parent"]["type"] in ("LabelFrame", "TLabelframe") else 10
            y = cursor.get(key, base)
            item["x"], item["y"] = 10, y
            cursor[key] = y + item["h"] + 6
            self.apply_geometry(item)

        if parsed["title"]:
            self.form_title = parsed["title"]
        self.update_form_title()
        self.deselect()
        self.refresh_explorer()

        n_pack_grid = sum(1 for item, wd in pairs if wd["geom"] and wd["geom"]["method"] != "place"
                          and id(item) in managed_ids)
        lines = [f"Se cargaron {len(self.widgets_data)} controles."]
        if n_pack_grid:
            lines.append(f"• {n_pack_grid} usaban pack/grid: dejé que Tk calculara su posición real "
                         "y la convertí a coordenadas.")
        if loose:
            lines.append(f"• {len(loose)} no tenían posición en el código (o mezclaban pack con grid): "
                         "los apilé a la izquierda.")
        if not parsed["size"]:
            lines.append("• El archivo no fija geometry(): usé el tamaño natural del contenido.")
        if parsed["converted"]:
            lines.append("• Convertidos a su versión tk: " + ", ".join(parsed["converted"]) + ".")
        if parsed["unsupported"]:
            lines.append("• No soportados (se ignoraron): " + ", ".join(parsed["unsupported"]) + ".")
        if parsed["tab_children"]:
            lines.append("• Había controles dentro de pestañas de un Notebook: quedaron fuera de él.")
        if parsed["dropped_options"]:
            lines.append(f"• {parsed['dropped_options']} opciones no literales (command=, variables…) se descartaron.")
        lines += ["", "Ojo: EXPORTAR genera solo la interfaz; la lógica de tu programa "
                      "(funciones, eventos) no se conserva. Exporta a un archivo nuevo."]
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Generar código Python
    # ------------------------------------------------------------------
    @staticmethod
    def unique_name(name, used):
        """Convierte el texto del inspector en un nombre de variable válido y único."""
        clean = re.sub(r"\W", "_", name) or "widget"
        if clean[0].isdigit() or keyword.iskeyword(clean):
            clean = f"w_{clean}"
        base, n = clean, 2
        while clean in used:
            clean = f"{base}_{n}"
            n += 1
        used.add(clean)
        return clean

    @staticmethod
    def build_options(item):
        t = item["type"]
        opts = []
        if t in TEXT_WIDGETS:
            opts.append(f"text={item['text']!r}")
        if t == "Message":
            opts.append(f"width={item['w']}")
        for key, value in item["extra"].items():
            if key not in HANDLED_OPTIONS:
                opts.append(f"{key}={value!r}")
        if t == "Treeview":
            ids = tuple(f"c{i}" for i in range(1, len(item["data"]["columns"]) + 1))
            opts += [f"columns={ids!r}", 'show="headings"']
        if t == "Combobox":
            opts.append(f"values={item['data']['values']!r}")
        if item["bg"]:
            opts.append(f"bg={item['bg']!r}")
        return opts

    def generate_widget_code(self, item, name, names):
        t, data, pad = item["type"], item["data"], " " * 8
        parent = "self" if item["parent"] is None else f"self.{names[id(item['parent'])]}"
        args = ", ".join([parent] + self.build_options(item))
        lines = [
            f"{pad}self.{name} = {class_ref(t)}({args})",
            f"{pad}self.{name}.place(x={item['x']}, y={item['y']}, width={item['w']}, height={item['h']})",
        ]
        if t in ENTRY_TYPES and item["text"]:
            lines.append(f"{pad}self.{name}.insert(0, {item['text']!r})")
        if t in TEXT_BOX_TYPES and item["text"]:
            lines.append(f"{pad}self.{name}.insert('1.0', {item['text']!r})")
        if t == "Combobox" and item["text"]:
            lines.append(f"{pad}self.{name}.set({item['text']!r})")
        if t == "Listbox":
            for value in data["values"]:
                lines.append(f"{pad}self.{name}.insert(tk.END, {value!r})")
        if t == "Treeview":
            n_cols = len(data["columns"])
            for i, head in enumerate(data["columns"], start=1):
                lines.append(f"{pad}self.{name}.heading('c{i}', text={head!r})")
                lines.append(f"{pad}self.{name}.column('c{i}', width=80)")
            for row in data["rows"]:
                values = tuple((list(row) + [""] * n_cols)[:n_cols])
                lines.append(f"{pad}self.{name}.insert('', tk.END, values={values!r})")
        if t == "Notebook":
            for n, tab_text in enumerate(data["tabs"], start=1):
                tab = f"{name}_tab{n}"
                lines.append(f"{pad}self.{tab} = tk.Frame(self.{name})")
                lines.append(f"{pad}self.{name}.add(self.{tab}, text={tab_text!r})")
        lines.append("")
        return lines

    def generate_code(self):
        used = set()
        names = {id(item): self.unique_name(item["name"], used) for item in self.widgets_data}
        header = ["import tkinter as tk"]
        types = {i["type"] for i in self.widgets_data}
        if types & TTK_WIDGETS:
            header.append("from tkinter import ttk")
        if "ScrolledText" in types:
            header.append("from tkinter import scrolledtext")
        used_custom = [c for c in CUSTOM_TYPES if c in types or any(c in CUSTOM_DEPS.get(t, []) for t in types)]
        if used_custom:
            header += ["import calendar", "import datetime", "import math", "import time"]
        helpers = []
        for c in used_custom:
            helpers += ["", "", CUSTOM_SOURCES[c]]
        w, h = self.form_w - FORM_PAD_W, self.form_h - FORM_PAD_H
        lines = header + helpers + ["", "", "class App(tk.Tk):", "    def __init__(self):", "        super().__init__()",
                          f"        self.title({self.form_title!r})", f'        self.geometry("{w}x{h}")']
        if self.form_bg != FORM_BG:
            lines.append(f"        self.configure(bg={self.form_bg!r})")
        lines += ["        self.crear_widgets()", "", "    def crear_widgets(self):"]
        if not self.widgets_data:
            lines.append("        pass")
        for item in self.widgets_data:   # el padre siempre se crea antes que sus hijos
            lines += self.generate_widget_code(item, names[id(item)], names)
        lines += ["", 'if __name__ == "__main__":', "    app = App()", "    app.mainloop()", ""]
        return "\n".join(lines)

    KW_RE = re.compile(r"\b(import|from|class|def|self|return|as|None|True|False)\b")
    NUM_RE = re.compile(r"\b\d+\b")
    STR_RE = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"")
    CMT_RE = re.compile(r"#.*")

    def refresh_code(self):
        self._code_job = None
        try:
            code = self.generate_code()
        except Exception as e:  # no queremos romper el diseñador por una vista previa
            code = f"# No se pudo generar el código: {e!r}"
        t = self.code_text
        top = t.yview()[0]
        t.config(state="normal")
        t.delete("1.0", "end")
        t.insert("1.0", code)
        for lineno, line in enumerate(code.split("\n"), start=1):
            for tag, regex in (("kw", self.KW_RE), ("num", self.NUM_RE), ("str", self.STR_RE), ("cmt", self.CMT_RE)):
                for m in regex.finditer(line):
                    t.tag_add(tag, f"{lineno}.{m.start()}", f"{lineno}.{m.end()}")
        t.config(state="disabled")
        t.yview_moveto(top)

    def export_code(self):
        if not self.widgets_data:
            messagebox.showwarning("Exportar", "No hay controles para exportar.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".py", initialfile=self.project_name,
            filetypes=[("Python", "*.py"), ("Todos los archivos", "*.*")], title="Exportar interfaz como..."
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.generate_code())
        except OSError as e:
            messagebox.showerror("Exportar", f"No se pudo guardar el archivo:\n{e}")
            return
        self.project_name = os.path.basename(path)
        self.dirty = False
        self.update_title()
        self.log(f"Interfaz exportada en: {path}")
        self.set_status(f"Exportado: {self.project_name}")

    def run_preview(self):
        """Ejecuta la interfaz generada en un proceso aparte (como el botón Iniciar de Visual Studio)."""
        if not self.widgets_data:
            self.set_status("No hay controles que ejecutar.")
            return
        if self.tmpdir is None:
            self.tmpdir = tempfile.mkdtemp(prefix="ministudio_")
        path = os.path.join(self.tmpdir, "preview.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.generate_code())
        self.log("Iniciando la interfaz…")
        try:
            proc = subprocess.Popen([sys.executable, path], stdout=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE, text=True)
        except OSError as e:
            self.log(f"No se pudo iniciar: {e}", "err")
            return

        def check():
            if proc.poll() is not None and proc.returncode != 0:
                self.show_output_tab("log")
                self.log("La interfaz terminó con errores:\n" + (proc.stderr.read() or "").strip(), "err")

        self.root.after(900, check)


if __name__ == "__main__":
    root = tk.Tk()
    app = FullTkinterBuilder(root)
    root.mainloop()