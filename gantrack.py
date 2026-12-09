import argparse
import csv
import os
import random
import re
import tkinter as tk
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional, Set, Tuple


NOTION_HEADERS = [
    "Name",
    "Blocked by",
    "Blocking",
    "Date",
    "Note",
    "Tags",
    "Urgency",
]

URGENCY_RANK = {
    "critical": 0,
    "urgent": 0,
    "p0": 0,
    "high": 1,
    "p1": 1,
    "medium": 2,
    "normal": 2,
    "p2": 2,
    "low": 3,
    "p3": 3,
}

SORT_LABEL_TO_MODE = {
    "Mặc định": "none",
    "Urgency: Cao → Thấp": "desc",
    "Urgency: Thấp → Cao": "asc",
}
SORT_MODE_TO_LABEL = {v: k for k, v in SORT_LABEL_TO_MODE.items()}

THEMES = {
    "light": {
        "bg": "#F1F5F9",
        "surface": "#FFFFFF",
        "time_bg": "#F4F6F9",
        "canvas_bg": "#FFFFFF",
        "weekend_bg": "#F8FAFC",
        "group_bg": "#E2E8F0",
        "group_text": "#0F172A",
        "row_sep": "#F1F5F9",
        "grid": "#E2E8F0",
        "grid_strong": "#CBD5E1",
        "border": "#CBD5E1",
        "text": "#0F172A",
        "text_muted": "#64748B",
        "btn_bg": "#E2E8F0",
        "btn_active": "#CBD5E1",
        "input_bg": "#FFFFFF",
        "note_bg": "#F8FAFC",
        "edge_default": "#64748B",
        "edge_out": "#2563EB",
        "edge_in": "#DC2626",
        "selected_outline": "#111827",
    },
    "dark": {
        "bg": "#0F172A",
        "surface": "#1E293B",
        "time_bg": "#162032",
        "canvas_bg": "#0B1220",
        "weekend_bg": "#111B2E",
        "group_bg": "#1E293B",
        "group_text": "#E2E8F0",
        "row_sep": "#172236",
        "grid": "#1E293B",
        "grid_strong": "#334155",
        "border": "#334155",
        "text": "#F1F5F9",
        "text_muted": "#94A3B8",
        "btn_bg": "#334155",
        "btn_active": "#475569",
        "input_bg": "#0F172A",
        "note_bg": "#0F172A",
        "edge_default": "#94A3B8",
        "edge_out": "#60A5FA",
        "edge_in": "#F87171",
        "selected_outline": "#F8FAFC",
    },
}


@dataclass
class GanttItem:
    name: str
    hex_id: str
    start_date: date
    end_date: date
    blocked_by: List[str] = field(default_factory=list)
    blocking: List[str] = field(default_factory=list)
    note: str = ""
    tags: str = ""
    urgency: str = "Medium"


def generate_unique_hex(existing: Set[str]) -> str:
    while True:
        code = f"{random.randint(0, 0xFFFFFFFF):08X}"
        if code not in existing:
            existing.add(code)
            return code


def parse_single_date(text: str) -> Optional[date]:
    text = text.strip()
    if not text:
        return None

    text_no_time = re.sub(
        r"\s+\d{1,2}:\d{2}(:\d{2})?(\s*[APap][Mm])?.*$", "", text
    ).strip()

    formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%B %d, %Y",
        "%b %d, %Y",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d-%m-%Y",
    ]
    for candidate in (text_no_time, text):
        for fmt in formats:
            try:
                return datetime.strptime(candidate, fmt).date()
            except ValueError:
                continue
    return None


def parse_notion_date_range(date_str: str) -> Tuple[date, date]:
    today = date.today()
    raw = (date_str or "").strip()
    if not raw:
        return today, today + timedelta(days=1)

    parts = re.split(r"\s*(?:→|->|\bto\b)\s*|\s+-\s+", raw, maxsplit=1)
    start = parse_single_date(parts[0])
    if start is None:
        start = today

    if len(parts) > 1 and parts[1].strip():
        end = parse_single_date(parts[1]) or start
    else:
        end = start

    if end < start:
        end = start
    return start, end


def format_notion_date_range(start: date, end: date) -> str:
    if start == end:
        return start.isoformat()
    return f"{start.isoformat()} → {end.isoformat()}"


def split_relations(value: str) -> List[str]:
    if not value:
        return []
    return [part.strip() for part in value.split(",") if part.strip()]


def get_primary_tag(tags_str: str) -> str:
    parts = [p.strip() for p in (tags_str or "").split(",") if p.strip()]
    return parts[0] if parts else "(Không có Tag)"


def get_urgency_rank(urgency: str) -> int:
    return URGENCY_RANK.get((urgency or "").strip().lower(), 4)


def format_relations(names: List[str], name_to_hex: Dict[str, str]) -> str:
    if not names:
        return "(Không có)"
    return ", ".join(
        f"{n} [{name_to_hex[n]}]" if n in name_to_hex else n for n in names
    )


def build_google_task(item: "GanttItem", name_to_hex: Dict[str, str]) -> Tuple[str, str]:
    tag = get_primary_tag(item.tags) if item.tags.strip() else ""
    title = f"{tag} - {item.name}" if tag else f"[{item.name}]"
    details = "\n".join(
        [
            f"Hex ID: {item.hex_id}",
            f"Blocking: {format_relations(item.blocking, name_to_hex)}",
            f"Blocked: {format_relations(item.blocked_by, name_to_hex)}",
            f"Note: {item.note}",
            f"Deadline: {item.end_date.isoformat()}",
        ]
    )
    return title, details


class ItemDialog(tk.Toplevel):
    """Hộp thoại thêm / sửa Gantt item (hỗ trợ Light/Dark theme)."""

    def __init__(
        self,
        parent: tk.Tk,
        title: str,
        all_names: List[str],
        theme: dict,
        item: Optional[GanttItem] = None,
    ):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.configure(bg=theme["bg"])
        self.result: Optional[dict] = None
        self.transient(parent)
        self.grab_set()

        pad = {"padx": 10, "pady": 5}
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Name *:").grid(row=0, column=0, sticky="w", **pad)
        self.name_var = tk.StringVar(value=item.name if item else "")
        ttk.Entry(frame, textvariable=self.name_var, width=42).grid(
            row=0, column=1, sticky="ew", **pad
        )

        ttk.Label(frame, text="Start Date (YYYY-MM-DD):").grid(
            row=1, column=0, sticky="w", **pad
        )
        self.start_var = tk.StringVar(
            value=item.start_date.isoformat() if item else date.today().isoformat()
        )
        ttk.Entry(frame, textvariable=self.start_var, width=42).grid(
            row=1, column=1, sticky="ew", **pad
        )

        ttk.Label(frame, text="End Date (YYYY-MM-DD):").grid(
            row=2, column=0, sticky="w", **pad
        )
        default_end = (
            item.end_date.isoformat()
            if item
            else (date.today() + timedelta(days=2)).isoformat()
        )
        self.end_var = tk.StringVar(value=default_end)
        ttk.Entry(frame, textvariable=self.end_var, width=42).grid(
            row=2, column=1, sticky="ew", **pad
        )

        ttk.Label(frame, text="Blocked by (click để chọn):").grid(
            row=3, column=0, sticky="nw", **pad
        )
        self.blocked_by_list = self._build_relation_picker(
            frame, 3, all_names, item.blocked_by if item else [], theme
        )

        ttk.Label(frame, text="Blocking (click để chọn):").grid(
            row=4, column=0, sticky="nw", **pad
        )
        self.blocking_list = self._build_relation_picker(
            frame, 4, all_names, item.blocking if item else [], theme
        )

        ttk.Label(frame, text="Tags (cách nhau dấu ','):").grid(
            row=5, column=0, sticky="w", **pad
        )
        self.tags_var = tk.StringVar(value=item.tags if item else "")
        ttk.Entry(frame, textvariable=self.tags_var, width=42).grid(
            row=5, column=1, sticky="ew", **pad
        )

        ttk.Label(frame, text="Urgency:").grid(row=6, column=0, sticky="w", **pad)
        self.urgency_var = tk.StringVar(value=item.urgency if item else "Medium")
        ttk.Combobox(
            frame,
            textvariable=self.urgency_var,
            values=["Critical", "High", "Medium", "Low", "Deprecated"],
            state="readonly",
            width=39,
        ).grid(row=6, column=1, sticky="ew", **pad)

        ttk.Label(frame, text="Note:").grid(row=7, column=0, sticky="nw", **pad)
        self.note_text = tk.Text(
            frame,
            width=42,
            height=4,
            font=("Segoe UI", 9),
            bg=theme["input_bg"],
            fg=theme["text"],
            insertbackground=theme["text"],
            relief=tk.SOLID,
            borderwidth=1,
        )
        self.note_text.grid(row=7, column=1, sticky="ew", **pad)
        if item and item.note:
            self.note_text.insert("1.0", item.note)

        if all_names:
            hint = "Tasks hiện có: " + ", ".join(all_names[:10])
            if len(all_names) > 10:
                hint += f" ... (+{len(all_names) - 10})"
            ttk.Label(
                frame,
                text=hint,
                style="Muted.TLabel",
                wraplength=420,
            ).grid(row=8, column=0, columnspan=2, sticky="w", padx=10, pady=(2, 6))

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=9, column=0, columnspan=2, sticky="e", pady=(8, 0))
        ttk.Button(btn_frame, text="Hủy", command=self.destroy).pack(
            side=tk.RIGHT, padx=5
        )
        ttk.Button(btn_frame, text="Lưu", command=self.on_save).pack(side=tk.RIGHT)

        self.bind("<Return>", lambda _e: self.on_save())
        self.bind("<Escape>", lambda _e: self.destroy())

    def _build_relation_picker(
        self,
        frame: ttk.Frame,
        row: int,
        all_names: List[str],
        selected: List[str],
        theme: dict,
    ) -> tk.Listbox:
        options = list(dict.fromkeys(all_names + selected))
        wrap = ttk.Frame(frame)
        wrap.grid(row=row, column=1, sticky="ew", padx=10, pady=5)
        listbox = tk.Listbox(
            wrap,
            selectmode=tk.MULTIPLE,
            exportselection=False,
            height=5,
            width=42,
            bg=theme["input_bg"],
            fg=theme["text"],
            relief=tk.SOLID,
            borderwidth=1,
            highlightthickness=0,
        )
        scroll = ttk.Scrollbar(wrap, orient=tk.VERTICAL, command=listbox.yview)
        listbox.configure(yscrollcommand=scroll.set)
        for idx, name in enumerate(options):
            listbox.insert(tk.END, name)
            if name in selected:
                listbox.selection_set(idx)
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        return listbox

    def on_save(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập Name.", parent=self)
            return

        start = parse_single_date(self.start_var.get())
        end = parse_single_date(self.end_var.get())
        if start is None or end is None:
            messagebox.showwarning(
                "Sai định dạng ngày",
                "Vui lòng nhập ngày theo định dạng YYYY-MM-DD.",
                parent=self,
            )
            return
        if end < start:
            messagebox.showwarning(
                "Ngày không hợp lệ",
                "End Date phải lớn hơn hoặc bằng Start Date.",
                parent=self,
            )
            return

        self.result = {
            "name": name,
            "start_date": start,
            "end_date": end,
            "blocked_by": [
                self.blocked_by_list.get(i) for i in self.blocked_by_list.curselection()
            ],
            "blocking": [
                self.blocking_list.get(i) for i in self.blocking_list.curselection()
            ],
            "tags": self.tags_var.get().strip(),
            "urgency": self.urgency_var.get().strip() or "Medium",
            "note": self.note_text.get("1.0", tk.END).strip(),
        }
        self.destroy()


class GoogleTaskDialog(tk.Toplevel):
    """Hộp thoại hiển thị tiêu đề và chi tiết Google Task, có nút copy riêng."""

    def __init__(self, parent: tk.Tk, title_text: str, details_text: str, theme: dict):
        super().__init__(parent)
        self.title("Google Task")
        self.resizable(False, False)
        self.configure(bg=theme["bg"])
        self.transient(parent)
        self.grab_set()

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Tiêu đề:").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        title_entry = ttk.Entry(frame, width=60)
        title_entry.insert(0, title_text)
        title_entry.configure(state="readonly")
        title_entry.grid(row=0, column=1, sticky="ew", padx=10, pady=5)
        ttk.Button(
            frame, text="Copy", command=lambda: self._copy(title_text)
        ).grid(row=0, column=2, padx=10, pady=5)

        ttk.Label(frame, text="Chi tiết:").grid(row=1, column=0, sticky="nw", padx=10, pady=5)
        details = tk.Text(
            frame,
            width=60,
            height=8,
            wrap=tk.WORD,
            font=("Segoe UI", 9),
            bg=theme["input_bg"],
            fg=theme["text"],
            relief=tk.SOLID,
            borderwidth=1,
        )
        details.insert("1.0", details_text)
        details.configure(state=tk.DISABLED)
        details.grid(row=1, column=1, sticky="ew", padx=10, pady=5)
        ttk.Button(
            frame, text="Copy", command=lambda: self._copy(details_text)
        ).grid(row=1, column=2, sticky="n", padx=10, pady=5)

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=2, column=0, columnspan=3, sticky="e", pady=(8, 0))
        ttk.Button(btn_frame, text="Đóng", command=self.destroy).pack(side=tk.RIGHT, padx=5)
        self.bind("<Escape>", lambda _e: self.destroy())

    def _copy(self, value: str):
        self.clipboard_clear()
        self.clipboard_append(value)


class GanttApp:
    URGENCY_COLORS = {
        "critical": ("#D9383A", "#8F1D1F"),
        "urgent": ("#D9383A", "#8F1D1F"),
        "p0": ("#D9383A", "#8F1D1F"),
        "high": ("#E67E22", "#A3520D"),
        "p1": ("#E67E22", "#A3520D"),
        "medium": ("#3498DB", "#1F6391"),
        "normal": ("#3498DB", "#1F6391"),
        "p2": ("#3498DB", "#1F6391"),
        "low": ("#2ECC71", "#1D8348"),
        "p3": ("#2ECC71", "#1D8348"),
        "deprecated": ("#95A5A6", "#5D6D7E"),
    }

    def __init__(
        self,
        root: tk.Tk,
        initial_file: Optional[str] = None,
        dark_mode: bool = False,
        group_by_tag: bool = False,
        sort_urgency: str = "none",
    ):
        self.root = root
        self.root.title("Gantt Chart - Notion CSV & Dependency Viewer")
        self.root.geometry("1220x790")
        self.root.minsize(960, 620)

        self.style = ttk.Style(self.root)
        self.style.theme_use("clam")

        self.dark_mode: bool = dark_mode
        self.group_by_tag_var = tk.BooleanVar(value=group_by_tag)
        self.sort_urgency_var = tk.StringVar(
            value=SORT_MODE_TO_LABEL.get(sort_urgency, "Mặc định")
        )

        self.items: List[GanttItem] = []
        self.selected_idx: Optional[int] = None
        self.multi_selected: Set[int] = set()
        self.day_width: int = 56
        self.left_pad: int = 40
        self.right_pad: int = 100
        self.bar_boxes: Dict[int, Tuple[float, float, float, float]] = {}

        self._build_ui()
        self.apply_theme()

        if initial_file:
            self.load_from_file(initial_file, show_success=False)

        self.render()

    @property
    def theme(self) -> dict:
        return THEMES["dark" if self.dark_mode else "light"]

    def _build_ui(self):
        # Thanh công cụ hàng 1: File & Item CRUD
        toolbar_top = ttk.Frame(self.root, padding=(10, 8, 10, 4))
        toolbar_top.pack(fill=tk.X)

        ttk.Button(toolbar_top, text="Import CSV / TXT", command=self.import_csv).pack(
            side=tk.LEFT, padx=3
        )
        ttk.Button(
            toolbar_top, text="Export CSV (Notion)", command=self.export_csv
        ).pack(side=tk.LEFT, padx=3)
        ttk.Button(
            toolbar_top, text="Export Deprecated", command=self.export_deprecated_csv
        ).pack(side=tk.LEFT, padx=3)

        ttk.Separator(toolbar_top, orient=tk.VERTICAL).pack(
            side=tk.LEFT, fill=tk.Y, padx=8
        )

        ttk.Button(toolbar_top, text="+ Thêm Item", command=self.add_item).pack(
            side=tk.LEFT, padx=3
        )
        ttk.Button(toolbar_top, text="Sửa Item", command=self.edit_selected_item).pack(
            side=tk.LEFT, padx=3
        )
        ttk.Button(
            toolbar_top, text="Xóa Item", command=self.delete_selected_item
        ).pack(side=tk.LEFT, padx=3)
        ttk.Button(
            toolbar_top, text="Deprecated", command=self.deprecate_selected_items
        ).pack(side=tk.LEFT, padx=3)
        ttk.Button(
            toolbar_top, text="Google Task", command=self.open_google_task_dialog
        ).pack(side=tk.LEFT, padx=3)

        ttk.Separator(toolbar_top, orient=tk.VERTICAL).pack(
            side=tk.LEFT, fill=tk.Y, padx=8
        )

        ttk.Button(toolbar_top, text="Zoom -", command=lambda: self.zoom(-10)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(toolbar_top, text="Zoom +", command=lambda: self.zoom(10)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(
            toolbar_top, text="Đổi mã HEX", command=self.regenerate_hex_codes
        ).pack(side=tk.LEFT, padx=4)

        self.theme_btn = ttk.Button(
            toolbar_top, text="", command=self.toggle_dark_mode
        )
        self.theme_btn.pack(side=tk.RIGHT, padx=4)

        # Thanh công cụ hàng 2: Grouping theo Tag & Sort theo Urgency
        toolbar_view = ttk.Frame(self.root, padding=(10, 2, 10, 8))
        toolbar_view.pack(fill=tk.X)

        ttk.Checkbutton(
            toolbar_view,
            text="Group theo Tag",
            variable=self.group_by_tag_var,
            command=self.render,
        ).pack(side=tk.LEFT, padx=(3, 14))

        ttk.Label(toolbar_view, text="Sắp xếp:").pack(side=tk.LEFT, padx=(0, 6))
        sort_cb = ttk.Combobox(
            toolbar_view,
            textvariable=self.sort_urgency_var,
            values=list(SORT_LABEL_TO_MODE.keys()),
            state="readonly",
            width=22,
        )
        sort_cb.pack(side=tk.LEFT)
        sort_cb.bind("<<ComboboxSelected>>", lambda _e: self.render())

        ttk.Label(
            toolbar_view,
            text="Click vào thanh HEX trên biểu đồ để xem chi tiết ở bên dưới",
            style="Muted.TLabel",
        ).pack(side=tk.RIGHT, padx=4)

        paned = ttk.PanedWindow(self.root, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        chart_container = ttk.Frame(paned)
        paned.add(chart_container, weight=3)

        self.time_canvas = tk.Canvas(chart_container, height=54, highlightthickness=0)
        self.time_canvas.grid(row=0, column=0, sticky="ew")

        self.chart_canvas = tk.Canvas(chart_container, highlightthickness=1)
        self.chart_canvas.grid(row=1, column=0, sticky="nsew")

        v_scroll = ttk.Scrollbar(
            chart_container, orient=tk.VERTICAL, command=self.chart_canvas.yview
        )
        v_scroll.grid(row=1, column=1, sticky="ns")

        h_scroll = ttk.Scrollbar(
            chart_container, orient=tk.HORIZONTAL, command=self._on_hscroll
        )
        h_scroll.grid(row=2, column=0, sticky="ew")

        self.chart_canvas.configure(
            yscrollcommand=v_scroll.set,
            xscrollcommand=lambda a, b: self._sync_hbar(h_scroll, a, b),
        )
        self.time_canvas.configure(
            xscrollcommand=lambda a, b: self._sync_hbar(h_scroll, a, b)
        )

        chart_container.rowconfigure(1, weight=1)
        chart_container.columnconfigure(0, weight=1)

        self.chart_canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.chart_canvas.bind("<Shift-MouseWheel>", self._on_shift_mousewheel)
        self.chart_canvas.bind(
            "<Button-4>", lambda _e: self.chart_canvas.yview_scroll(-1, "units")
        )
        self.chart_canvas.bind(
            "<Button-5>", lambda _e: self.chart_canvas.yview_scroll(1, "units")
        )
        self.chart_canvas.bind("<Button-1>", self._on_canvas_click)

        detail_frame = ttk.LabelFrame(
            paned, text="Chi tiết Gantt Item được chọn", padding=12
        )
        paned.add(detail_frame, weight=1)

        self.detail_vars: Dict[str, tk.StringVar] = {
            "hex_id": tk.StringVar(value="-"),
            "name": tk.StringVar(value="-"),
            "date": tk.StringVar(value="-"),
            "urgency": tk.StringVar(value="-"),
            "tags": tk.StringVar(value="-"),
            "blocked_by": tk.StringVar(value="-"),
            "blocking": tk.StringVar(value="-"),
        }

        info_grid = ttk.Frame(detail_frame)
        info_grid.pack(fill=tk.X)

        fields_layout = [
            ("HEX ID:", "hex_id", 0, 0),
            ("Name:", "name", 0, 2),
            ("Date:", "date", 1, 0),
            ("Urgency:", "urgency", 1, 2),
            ("Tags:", "tags", 2, 0),
            ("Blocked by:", "blocked_by", 2, 2),
            ("Blocking:", "blocking", 3, 0),
        ]

        for label_text, key, r, c in fields_layout:
            ttk.Label(
                info_grid, text=label_text, font=("Segoe UI", 9, "bold")
            ).grid(row=r, column=c, sticky="w", padx=(0, 8), pady=3)
            font_val = ("Consolas", 10, "bold") if key == "hex_id" else ("Segoe UI", 9)
            ttk.Label(
                info_grid,
                textvariable=self.detail_vars[key],
                font=font_val,
                wraplength=380,
            ).grid(row=r, column=c + 1, sticky="w", padx=(0, 24), pady=3)

        info_grid.columnconfigure(1, weight=1)
        info_grid.columnconfigure(3, weight=1)

        note_row = ttk.Frame(detail_frame)
        note_row.pack(fill=tk.BOTH, expand=True, pady=(6, 0))
        ttk.Label(note_row, text="Note:", font=("Segoe UI", 9, "bold")).pack(
            anchor="w"
        )
        self.note_display = tk.Text(
            note_row,
            height=4,
            wrap=tk.WORD,
            font=("Segoe UI", 9),
            state=tk.DISABLED,
            relief=tk.SOLID,
            borderwidth=1,
        )
        self.note_display.pack(fill=tk.BOTH, expand=True, pady=(3, 0))

    def toggle_dark_mode(self):
        self.dark_mode = not self.dark_mode
        self.apply_theme()
        self.render()

    def apply_theme(self):
        t = self.theme
        self.root.configure(bg=t["bg"])

        self.style.configure(".", background=t["bg"], foreground=t["text"])
        self.style.configure("TFrame", background=t["bg"])
        self.style.configure("TLabel", background=t["bg"], foreground=t["text"])
        self.style.configure("Muted.TLabel", background=t["bg"], foreground=t["text_muted"])
        self.style.configure("TCheckbutton", background=t["bg"], foreground=t["text"])
        self.style.map(
            "TCheckbutton",
            background=[("active", t["bg"])],
            indicatorcolor=[("selected", "#3B82F6"), ("!selected", t["input_bg"])],
        )
        self.style.configure(
            "TLabelframe",
            background=t["bg"],
            foreground=t["text"],
            bordercolor=t["border"],
        )
        self.style.configure(
            "TLabelframe.Label", background=t["bg"], foreground=t["text"]
        )
        self.style.configure(
            "TButton",
            background=t["btn_bg"],
            foreground=t["text"],
            bordercolor=t["border"],
            padding=(8, 4),
        )
        self.style.map(
            "TButton",
            background=[("active", t["btn_active"]), ("pressed", t["btn_active"])],
        )
        self.style.configure(
            "TEntry",
            fieldbackground=t["input_bg"],
            foreground=t["text"],
            insertcolor=t["text"],
            bordercolor=t["border"],
        )
        self.style.configure(
            "TCombobox",
            fieldbackground=t["input_bg"],
            background=t["btn_bg"],
            foreground=t["text"],
            arrowcolor=t["text"],
            bordercolor=t["border"],
        )
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", t["input_bg"])],
            foreground=[("readonly", t["text"])],
        )
        self.style.configure(
            "TScrollbar",
            background=t["btn_bg"],
            troughcolor=t["bg"],
            bordercolor=t["border"],
            arrowcolor=t["text"],
        )
        self.style.configure("TPanedwindow", background=t["bg"])
        self.style.configure("TSeparator", background=t["border"])

        self.time_canvas.configure(bg=t["time_bg"])
        self.chart_canvas.configure(
            bg=t["canvas_bg"], highlightbackground=t["border"]
        )
        self.note_display.configure(
            bg=t["note_bg"], fg=t["text"], insertbackground=t["text"]
        )
        self.theme_btn.configure(
            text="☀ Light Mode" if self.dark_mode else "🌙 Dark Mode"
        )

    def _on_hscroll(self, *args):
        self.chart_canvas.xview(*args)
        self.time_canvas.xview(*args)

    def _sync_hbar(self, scrollbar: ttk.Scrollbar, first: str, last: str):
        scrollbar.set(first, last)

    def _on_mousewheel(self, event):
        delta = -1 if event.delta > 0 else 1
        self.chart_canvas.yview_scroll(delta, "units")

    def _on_shift_mousewheel(self, event):
        delta = -1 if event.delta > 0 else 1
        self.chart_canvas.xview_scroll(delta, "units")
        self.time_canvas.xview_scroll(delta, "units")

    def _sync_bidirectional_relations(self):
        name_to_item = {it.name: it for it in self.items}
        for it in self.items:
            for target_name in list(it.blocking):
                target = name_to_item.get(target_name)
                if target and it.name not in target.blocked_by:
                    target.blocked_by.append(it.name)
            for blocker_name in list(it.blocked_by):
                blocker = name_to_item.get(blocker_name)
                if blocker and it.name not in blocker.blocking:
                    blocker.blocking.append(it.name)

    def _compute_edges(self) -> List[Tuple[int, int]]:
        name_to_idx = {it.name: idx for idx, it in enumerate(self.items)}
        edges: Set[Tuple[int, int]] = set()
        for idx, it in enumerate(self.items):
            for b_name in it.blocking:
                dst = name_to_idx.get(b_name)
                if dst is not None and dst != idx:
                    edges.add((idx, dst))
            for pred_name in it.blocked_by:
                src = name_to_idx.get(pred_name)
                if src is not None and src != idx:
                    edges.add((src, idx))
        return sorted(edges)

    def _get_display_layout(self) -> Tuple[List[int], Dict[int, str]]:
        """
        Tính thứ tự hiển thị của các item theo trạng thái Group theo Tag & Sort theo Urgency.
        Trả về:
          - display_order: danh sách index trong self.items theo thứ tự từ trên xuống dưới
          - group_headers: ánh xạ vị trí hiển thị `pos` -> nhãn tiêu đề nhóm
        """
        sort_mode = SORT_LABEL_TO_MODE.get(self.sort_urgency_var.get(), "none")

        def sort_key(idx: int):
            it = self.items[idx]
            rank = get_urgency_rank(it.urgency)
            if sort_mode == "desc":
                return (rank, it.start_date, it.name.lower())
            # asc: Low -> Medium -> High -> Critical, không rõ xếp cuối
            return (0 if rank < 4 else 1, -rank, it.start_date, it.name.lower())

        if not self.group_by_tag_var.get():
            order = list(range(len(self.items)))
            if sort_mode != "none":
                order.sort(key=sort_key)
            return order, {}

        buckets: Dict[str, List[int]] = {}
        for idx, it in enumerate(self.items):
            tag = get_primary_tag(it.tags)
            buckets.setdefault(tag, []).append(idx)

        sorted_tags = sorted(
            buckets.keys(),
            key=lambda k: (k == "(Không có Tag)", k.lower()),
        )

        display_order: List[int] = []
        group_headers: Dict[int, str] = {}
        for tag in sorted_tags:
            bucket = buckets[tag]
            if sort_mode != "none":
                bucket.sort(key=sort_key)
            group_headers[len(display_order)] = f"Tag: {tag} ({len(bucket)})"
            display_order.extend(bucket)

        return display_order, group_headers

    def zoom(self, delta: int):
        self.day_width = max(24, min(110, self.day_width + delta))
        self.render()

    def regenerate_hex_codes(self):
        used: Set[str] = set()
        for it in self.items:
            it.hex_id = generate_unique_hex(used)
        self.render()
        if self.selected_idx is not None:
            self._update_detail_panel(self.selected_idx)

    def render(self):
        t = self.theme
        self.time_canvas.delete("all")
        self.chart_canvas.delete("all")
        self.bar_boxes.clear()

        if not self.items:
            self.time_canvas.create_text(
                20, 27, anchor="w", text="Chưa có dữ liệu Gantt", fill=t["text_muted"]
            )
            self.chart_canvas.configure(scrollregion=(0, 0, 800, 400))
            self.time_canvas.configure(scrollregion=(0, 0, 800, 54))
            return

        min_date = min(it.start_date for it in self.items) - timedelta(days=1)
        max_date = max(it.end_date for it in self.items) + timedelta(days=2)
        total_days = (max_date - min_date).days + 1

        canvas_w = max(900, self.left_pad + total_days * self.day_width + self.right_pad)
        edges = self._compute_edges()
        display_order, group_headers = self._get_display_layout()
        row_pos = {item_idx: pos for pos, item_idx in enumerate(display_order)}

        in_edges: Dict[int, List[Tuple[int, int]]] = {
            i: [] for i in range(len(self.items))
        }
        out_edges: Dict[int, List[Tuple[int, int]]] = {
            i: [] for i in range(len(self.items))
        }
        for src, dst in edges:
            out_edges[src].append((src, dst))
            in_edges[dst].append((src, dst))

        # Sắp xếp cổng theo vị trí hiển thị thực tế sau khi group/sort
        for i in range(len(self.items)):
            out_edges[i].sort(key=lambda e: row_pos[e[1]])
            in_edges[i].sort(key=lambda e: row_pos[e[0]])

        row_tops: Dict[int, float] = {}
        row_heights: Dict[int, float] = {}
        bar_heights: Dict[int, float] = {}
        header_positions: List[Tuple[float, str]] = []

        cur_y = 14.0
        for pos, item_idx in enumerate(display_order):
            if pos in group_headers:
                header_positions.append((cur_y, group_headers[pos]))
                cur_y += 34.0

            max_ports = max(len(in_edges[item_idx]), len(out_edges[item_idx]), 1)
            bar_h = max(30.0, max_ports * 9.0 + 10.0)
            row_h = bar_h + 36.0
            row_tops[item_idx] = cur_y
            bar_heights[item_idx] = bar_h
            row_heights[item_idx] = row_h
            cur_y += row_h

        canvas_h = max(420.0, cur_y + 30.0)

        self._draw_time_axis(min_date, total_days, canvas_w, canvas_h)

        # Vẽ tiêu đề các nhóm Tag (nếu đang bật Group theo Tag)
        for hy, label in header_positions:
            self.chart_canvas.create_rectangle(
                0, hy, canvas_w, hy + 26, fill=t["group_bg"], outline=""
            )
            self.chart_canvas.create_line(
                0, hy + 26, canvas_w, hy + 26, fill=t["border"], width=1
            )
            self.chart_canvas.create_text(
                14,
                hy + 13,
                anchor="w",
                text=f"▾  {label}",
                fill=t["group_text"],
                font=("Segoe UI", 9, "bold"),
            )

        for item_idx in display_order:
            sep_y = row_tops[item_idx] + row_heights[item_idx] - 8
            self.chart_canvas.create_line(
                0, sep_y, canvas_w, sep_y, fill=t["row_sep"], width=1
            )

        for item_idx in display_order:
            it = self.items[item_idx]
            x1 = self.left_pad + (it.start_date - min_date).days * self.day_width
            x2 = self.left_pad + ((it.end_date - min_date).days + 1) * self.day_width
            y1 = row_tops[item_idx] + 10.0
            y2 = y1 + bar_heights[item_idx]
            self.bar_boxes[item_idx] = (x1, y1, x2, y2)

        self._draw_dependencies(edges, in_edges, out_edges, row_pos)

        for item_idx in display_order:
            it = self.items[item_idx]
            x1, y1, x2, y2 = self.bar_boxes[item_idx]
            fill_col, border_col = self.URGENCY_COLORS.get(
                it.urgency.strip().lower(), ("#3498DB", "#1F6391")
            )
            is_selected = item_idx in self.multi_selected
            outline_col = t["selected_outline"] if is_selected else border_col
            outline_w = 2.6 if is_selected else 1.4

            tag = f"item_{item_idx}"
            self.chart_canvas.create_rectangle(
                x1,
                y1,
                x2,
                y2,
                fill=fill_col,
                outline=outline_col,
                width=outline_w,
                tags=(tag, "gantt_item"),
            )

            bar_w = x2 - x1
            cy = (y1 + y2) / 2
            if bar_w >= 62:
                self.chart_canvas.create_text(
                    (x1 + x2) / 2,
                    cy,
                    text=it.hex_id,
                    fill="#FFFFFF",
                    font=("Consolas", 9, "bold"),
                    tags=(tag, "gantt_item"),
                )
            else:
                self.chart_canvas.create_text(
                    x2 + 6,
                    cy,
                    anchor="w",
                    text=it.hex_id,
                    fill=t["text"],
                    font=("Consolas", 8, "bold"),
                    tags=(tag, "gantt_item"),
                )

        self.time_canvas.configure(scrollregion=(0, 0, canvas_w, 54))
        self.chart_canvas.configure(scrollregion=(0, 0, canvas_w, canvas_h))

    def _draw_time_axis(
        self, min_date: date, total_days: int, canvas_w: float, canvas_h: float
    ):
        t = self.theme
        self.time_canvas.create_text(
            12,
            12,
            anchor="w",
            text="TIME  ──────────────────────────────────────────────────────────►",
            fill=t["text_muted"],
            font=("Segoe UI", 8, "bold"),
        )
        self.time_canvas.create_line(0, 53, canvas_w, 53, fill=t["grid_strong"], width=1)

        for d in range(total_days):
            cur = min_date + timedelta(days=d)
            x = self.left_pad + d * self.day_width
            is_weekend = cur.weekday() >= 5

            if is_weekend:
                self.chart_canvas.create_rectangle(
                    x, 0, x + self.day_width, canvas_h, fill=t["weekend_bg"], outline=""
                )

            grid_col = (
                t["grid_strong"] if cur.day == 1 or cur.weekday() == 0 else t["grid"]
            )
            self.chart_canvas.create_line(x, 0, x, canvas_h, fill=grid_col, width=1)
            self.time_canvas.create_line(x, 22, x, 54, fill=t["grid_strong"], width=1)

            label = cur.strftime("%d/%m") if self.day_width >= 40 else cur.strftime("%d")
            self.time_canvas.create_text(
                x + self.day_width / 2,
                38,
                text=label,
                fill=t["text"] if not is_weekend else t["text_muted"],
                font=("Segoe UI", 8, "bold" if cur.weekday() == 0 else "normal"),
            )

    def _draw_dependencies(
        self,
        edges: List[Tuple[int, int]],
        in_edges: Dict[int, List[Tuple[int, int]]],
        out_edges: Dict[int, List[Tuple[int, int]]],
        row_pos: Dict[int, int],
    ):
        if not edges:
            return

        t = self.theme
        out_port_y: Dict[Tuple[int, int], float] = {}
        in_port_y: Dict[Tuple[int, int], float] = {}

        for i, edge_list in out_edges.items():
            if not edge_list:
                continue
            _, y1, _, y2 = self.bar_boxes[i]
            n = len(edge_list)
            usable_h = (y2 - y1) - 10.0
            for idx, e in enumerate(edge_list):
                offset = usable_h / 2 if n == 1 else (idx / (n - 1)) * usable_h
                out_port_y[e] = y1 + 5.0 + offset

        for i, edge_list in in_edges.items():
            if not edge_list:
                continue
            _, y1, _, y2 = self.bar_boxes[i]
            n = len(edge_list)
            usable_h = (y2 - y1) - 10.0
            for idx, e in enumerate(edge_list):
                offset = usable_h / 2 if n == 1 else (idx / (n - 1)) * usable_h
                in_port_y[e] = y1 + 5.0 + offset

        used_v_segs: List[Tuple[float, float, float]] = []
        used_h_segs: List[Tuple[float, float, float]] = []

        def v_collides(x: float, ya: float, yb: float) -> bool:
            ymin, ymax = min(ya, yb), max(ya, yb)
            for ux, uy1, uy2 in used_v_segs:
                if not (ymax < uy1 - 2 or ymin > uy2 + 2) and abs(x - ux) < 7.0:
                    return True
            return False

        def h_collides(y: float, xa: float, xb: float) -> bool:
            xmin, xmax = min(xa, xb), max(xa, xb)
            for uy, ux1, ux2 in used_h_segs:
                if not (xmax < ux1 - 2 or xmin > ux2 + 2) and abs(y - uy) < 7.0:
                    return True
            return False

        def hits_intermediate_bar(x: float, src_idx: int, dst_idx: int) -> bool:
            lo = min(row_pos[src_idx], row_pos[dst_idx])
            hi = max(row_pos[src_idx], row_pos[dst_idx])
            for mid_idx, pos in row_pos.items():
                if lo < pos < hi:
                    bx1, _, bx2, _ = self.bar_boxes[mid_idx]
                    if bx1 - 6 <= x <= bx2 + 6:
                        return True
            return False

        def alloc_x_range(
            x_low: float, x_high: float, ya: float, yb: float, src_idx: int, dst_idx: int
        ) -> Optional[float]:
            mid = (x_low + x_high) / 2
            step = 8.0
            max_steps = int((x_high - x_low) / (2 * step)) + 1
            for k in range(max_steps):
                for sign in (1, -1) if k > 0 else (1,):
                    cand = mid + sign * k * step
                    if x_low <= cand <= x_high:
                        if not v_collides(cand, ya, yb) and not hits_intermediate_bar(
                            cand, src_idx, dst_idx
                        ):
                            return cand
            return None

        def alloc_x_dir(preferred: float, ya: float, yb: float, direction: int) -> float:
            step = 8.0 * direction
            for k in range(60):
                cand = preferred + k * step
                if not v_collides(cand, ya, yb):
                    return cand
            return preferred

        def alloc_y_gutter(preferred: float, xa: float, xb: float, dst_idx: int) -> float:
            _, by1, _, by2 = self.bar_boxes[dst_idx]
            candidates = [preferred]
            for k in range(1, 20):
                candidates.append(preferred - k * 7.0)
                candidates.append(preferred + k * 7.0)
            for cand in candidates:
                overlaps_bar = any(
                    bar_y1 - 4 <= cand <= bar_y2 + 4
                    for _, bar_y1, _, bar_y2 in self.bar_boxes.values()
                )
                if not overlaps_bar and not h_collides(cand, xa, xb):
                    return cand
            for cand in candidates:
                if not (by1 - 2 <= cand <= by2 + 2) and not h_collides(cand, xa, xb):
                    return cand
            return preferred

        for edge in edges:
            src, dst = edge
            _, _, sx, _ = self.bar_boxes[src]
            dx, _, _, _ = self.bar_boxes[dst]
            sy = out_port_y[edge]
            dy = in_port_y[edge]

            pts: List[Tuple[float, float]] = []

            if dx >= sx + 22:
                x_mid = alloc_x_range(sx + 10, dx - 10, sy, dy, src, dst)
                if x_mid is not None:
                    pts = [(sx, sy), (x_mid, sy), (x_mid, dy), (dx, dy)]

            if not pts:
                _, dst_y1, _, dst_y2 = self.bar_boxes[dst]
                pref_yg = dst_y1 - 12.0 if row_pos[src] < row_pos[dst] else dst_y2 + 12.0
                x_out = alloc_x_dir(sx + 14.0, sy, pref_yg, direction=1)
                x_in = alloc_x_dir(dx - 14.0, pref_yg, dy, direction=-1)
                y_g = alloc_y_gutter(pref_yg, min(x_out, x_in), max(x_out, x_in), dst)
                x_out = alloc_x_dir(sx + 14.0, sy, y_g, direction=1)
                x_in = alloc_x_dir(dx - 14.0, y_g, dy, direction=-1)
                pts = [
                    (sx, sy),
                    (x_out, sy),
                    (x_out, y_g),
                    (x_in, y_g),
                    (x_in, dy),
                    (dx, dy),
                ]

            for p1, p2 in zip(pts[:-1], pts[1:]):
                if abs(p1[0] - p2[0]) < 1e-3:
                    used_v_segs.append((p1[0], min(p1[1], p2[1]), max(p1[1], p2[1])))
                else:
                    used_h_segs.append((p1[1], min(p1[0], p2[0]), max(p1[0], p2[0])))

            is_related = self.selected_idx in (src, dst)
            if self.selected_idx == src:
                line_col = t["edge_out"]
                line_w = 2.2
            elif self.selected_idx == dst:
                line_col = t["edge_in"]
                line_w = 2.2
            else:
                line_col = t["edge_default"]
                line_w = 1.5

            flat_pts = [coord for pt in pts for coord in pt]
            self.chart_canvas.create_line(
                *flat_pts,
                fill=line_col,
                width=line_w,
                arrow=tk.LAST,
                arrowshape=(8, 10, 4),
                joinstyle=tk.MITER,
                tags=(f"edge_{src}_{dst}", "dep_edge"),
            )
            if is_related:
                self.chart_canvas.tag_raise(f"edge_{src}_{dst}")

    def _on_canvas_click(self, event):
        cx = self.chart_canvas.canvasx(event.x)
        cy = self.chart_canvas.canvasy(event.y)

        clicked_idx: Optional[int] = None
        for idx, (x1, y1, x2, y2) in self.bar_boxes.items():
            if x1 <= cx <= x2 and y1 <= cy <= y2:
                clicked_idx = idx
                break

        ctrl = bool(event.state & 0x0004)
        if clicked_idx is None:
            if not ctrl:
                self.multi_selected.clear()
                self.selected_idx = None
        elif ctrl:
            if clicked_idx in self.multi_selected:
                self.multi_selected.discard(clicked_idx)
                if self.selected_idx == clicked_idx:
                    self.selected_idx = max(self.multi_selected, default=None)
            else:
                self.multi_selected.add(clicked_idx)
                self.selected_idx = clicked_idx
        else:
            self.multi_selected = {clicked_idx}
            self.selected_idx = clicked_idx
        self.render()
        self._update_detail_panel(self.selected_idx)

    def _update_detail_panel(self, idx: Optional[int]):
        if idx is None or not (0 <= idx < len(self.items)):
            for k in self.detail_vars:
                self.detail_vars[k].set("-")
            self._set_note_text("")
            return

        it = self.items[idx]
        duration = (it.end_date - it.start_date).days + 1
        name_to_hex = {x.name: x.hex_id for x in self.items}

        self.detail_vars["hex_id"].set(it.hex_id)
        self.detail_vars["name"].set(it.name)
        self.detail_vars["date"].set(
            f"{format_notion_date_range(it.start_date, it.end_date)} ({duration} ngày)"
        )
        self.detail_vars["urgency"].set(it.urgency or "-")
        self.detail_vars["tags"].set(it.tags or "-")
        self.detail_vars["blocked_by"].set(format_relations(it.blocked_by, name_to_hex))
        self.detail_vars["blocking"].set(format_relations(it.blocking, name_to_hex))
        self._set_note_text(it.note)

    def _set_note_text(self, text: str):
        self.note_display.configure(state=tk.NORMAL)
        self.note_display.delete("1.0", tk.END)
        self.note_display.insert("1.0", text)
        self.note_display.configure(state=tk.DISABLED)

    def add_item(self):
        dlg = ItemDialog(
            self.root,
            "Thêm Gantt Item",
            [it.name for it in self.items],
            theme=self.theme,
        )
        self.root.wait_window(dlg)
        if not dlg.result:
            return

        used = {it.hex_id for it in self.items}
        self.items.append(
            GanttItem(
                name=dlg.result["name"],
                hex_id=generate_unique_hex(used),
                start_date=dlg.result["start_date"],
                end_date=dlg.result["end_date"],
                blocked_by=dlg.result["blocked_by"],
                blocking=dlg.result["blocking"],
                note=dlg.result["note"],
                tags=dlg.result["tags"],
                urgency=dlg.result["urgency"],
            )
        )
        self._sync_bidirectional_relations()
        self.selected_idx = len(self.items) - 1
        self.multi_selected = {self.selected_idx}
        self.render()
        self._update_detail_panel(self.selected_idx)

    def open_google_task_dialog(self):
        if self.selected_idx is None:
            messagebox.showinfo("Thông báo", "Vui lòng chọn 1 Gantt item để tạo Google Task.")
            return
        it = self.items[self.selected_idx]
        name_to_hex = {x.name: x.hex_id for x in self.items}
        title, details = build_google_task(it, name_to_hex)
        GoogleTaskDialog(self.root, title, details, theme=self.theme)

    def deprecate_selected_items(self):
        targets = set(self.multi_selected)
        if not targets and self.selected_idx is not None:
            targets.add(self.selected_idx)
        if not targets:
            messagebox.showinfo("Thông báo", "Vui lòng chọn ít nhất 1 Gantt item để deprecated.")
            return
        for idx in targets:
            self.items[idx].urgency = "Deprecated"
        self.render()
        self._update_detail_panel(self.selected_idx)

    def edit_selected_item(self):
        if self.selected_idx is None:
            messagebox.showinfo("Thông báo", "Vui lòng chọn 1 Gantt item để sửa.")
            return
        cur = self.items[self.selected_idx]
        old_name = cur.name
        dlg = ItemDialog(
            self.root,
            "Sửa Gantt Item",
            [it.name for i, it in enumerate(self.items) if i != self.selected_idx],
            theme=self.theme,
            item=cur,
        )
        self.root.wait_window(dlg)
        if not dlg.result:
            return

        new_name = dlg.result["name"]
        cur.name = new_name
        cur.start_date = dlg.result["start_date"]
        cur.end_date = dlg.result["end_date"]
        cur.blocked_by = dlg.result["blocked_by"]
        cur.blocking = dlg.result["blocking"]
        cur.note = dlg.result["note"]
        cur.tags = dlg.result["tags"]
        cur.urgency = dlg.result["urgency"]

        if old_name != new_name:
            for it in self.items:
                it.blocked_by = [new_name if x == old_name else x for x in it.blocked_by]
                it.blocking = [new_name if x == old_name else x for x in it.blocking]

        self._sync_bidirectional_relations()
        self.render()
        self._update_detail_panel(self.selected_idx)

    def delete_selected_item(self):
        if self.selected_idx is None:
            messagebox.showinfo("Thông báo", "Vui lòng chọn 1 Gantt item để xóa.")
            return
        target = self.items[self.selected_idx]
        if not messagebox.askyesno(
            "Xác nhận xóa", f"Xóa Gantt item '{target.name}' [{target.hex_id}]?"
        ):
            return

        del self.items[self.selected_idx]
        for it in self.items:
            it.blocked_by = [x for x in it.blocked_by if x != target.name]
            it.blocking = [x for x in it.blocking if x != target.name]

        self.multi_selected.clear()
        self.selected_idx = None
        self.render()
        self._update_detail_panel(None)

    def load_from_file(self, path: str, show_success: bool = True) -> bool:
        if not os.path.isfile(path):
            messagebox.showerror("Không tìm thấy file", f"Đường dẫn không tồn tại:\n{path}")
            return False

        try:
            with open(path, "r", encoding="utf-8-sig", newline="") as f:
                sample = f.read(4096)
                f.seek(0)
                first_line = sample.splitlines()[0] if sample else ""

                if "\t" in first_line:
                    dialect = csv.excel_tab
                else:
                    try:
                        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
                    except csv.Error:
                        dialect = csv.excel

                reader = csv.DictReader(f, dialect=dialect)
                if not reader.fieldnames:
                    raise ValueError("File rỗng hoặc thiếu dòng tiêu đề.")

                field_map = {col.strip().lower(): col for col in reader.fieldnames if col}

                def get_col(row: dict, key: str) -> str:
                    orig = field_map.get(key.lower())
                    return (row.get(orig) or "").strip() if orig else ""

                new_items: List[GanttItem] = []
                used_hex: Set[str] = set()
                for row in reader:
                    name = get_col(row, "Name")
                    if not name:
                        continue
                    start, end = parse_notion_date_range(get_col(row, "Date"))
                    new_items.append(
                        GanttItem(
                            name=name,
                            hex_id=generate_unique_hex(used_hex),
                            start_date=start,
                            end_date=end,
                            blocked_by=split_relations(get_col(row, "Blocked by")),
                            blocking=split_relations(get_col(row, "Blocking")),
                            note=get_col(row, "Note"),
                            tags=get_col(row, "Tags"),
                            urgency=get_col(row, "Urgency") or "Medium",
                        )
                    )

            if not new_items:
                messagebox.showwarning(
                    "Không có dữ liệu",
                    "Không tìm thấy bản ghi hợp lệ (kiểm tra lại cột Name).",
                )
                return False

            self.items = new_items
            self._sync_bidirectional_relations()
            self.multi_selected.clear()
            self.selected_idx = None
            self.render()
            self._update_detail_panel(None)
            self.root.title(
                f"Gantt Chart - {os.path.basename(path)} ({len(self.items)} items)"
            )
            if show_success:
                messagebox.showinfo(
                    "Import thành công", f"Đã nạp {len(self.items)} Gantt item."
                )
            return True
        except Exception as exc:
            messagebox.showerror("Lỗi Import dữ liệu", str(exc))
            return False

    def import_csv(self):
        path = filedialog.askopenfilename(
            title="Import CSV / TXT chuẩn Notion",
            filetypes=[("CSV / TXT / TSV files", "*.csv *.txt *.tsv"), ("All files", "*.*")],
        )
        if path:
            self.load_from_file(path, show_success=True)

    def export_csv(self):
        if not self.items:
            messagebox.showinfo("Thông báo", "Chưa có dữ liệu để xuất CSV.")
            return
        self._export_items(self.items, "Export CSV chuẩn Notion")

    def export_deprecated_csv(self):
        items = [it for it in self.items if it.urgency.strip().lower() == "deprecated"]
        if not items:
            messagebox.showinfo("Thông báo", "Chưa có item Deprecated để xuất.")
            return
        self._export_items(items, "Export Deprecated CSV", initialfile="deprecated.csv")

    def _export_items(self, items: List[GanttItem], title: str, initialfile: str = ""):
        path = filedialog.asksaveasfilename(
            title=title,
            defaultextension=".csv",
            initialfile=initialfile,
            filetypes=[("CSV files", "*.csv"), ("Tab-separated TXT", "*.txt *.tsv")],
        )
        if not path:
            return

        delimiter = "\t" if path.lower().endswith((".tsv", ".txt")) else ","
        try:
            self._sync_bidirectional_relations()
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f, delimiter=delimiter)
                writer.writerow(NOTION_HEADERS)
                for it in items:
                    writer.writerow(
                        [
                            it.name,
                            ", ".join(it.blocked_by),
                            ", ".join(it.blocking),
                            format_notion_date_range(it.start_date, it.end_date),
                            it.note,
                            it.tags,
                            it.urgency,
                        ]
                    )
            messagebox.showinfo(
                "Export thành công", f"Đã xuất {len(items)} item ra:\n{path}"
            )
        except Exception as exc:
            messagebox.showerror("Lỗi Export CSV", str(exc))


def parse_args():
    parser = argparse.ArgumentParser(
        description="Hiển thị biểu đồ Gantt từ file dữ liệu Notion (CSV/TXT)."
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="Đường dẫn tới file .txt / .csv / .tsv cần tự động import khi khởi chạy",
    )
    parser.add_argument(
        "--dark",
        action="store_true",
        help="Khởi chạy ở chế độ Dark Mode",
    )
    parser.add_argument(
        "--group-tag",
        action="store_true",
        help="Tự động bật Group theo Tag khi khởi chạy",
    )
    parser.add_argument(
        "--sort-urgency",
        choices=["none", "desc", "asc"],
        default="none",
        help="Sắp xếp theo Urgency khi khởi chạy (none, desc=Cao->Thấp, asc=Thấp->Cao)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    root = tk.Tk()
    GanttApp(
        root,
        initial_file=args.file,
        dark_mode=args.dark,
        group_by_tag=args.group_tag,
        sort_urgency=args.sort_urgency,
    )
    root.mainloop()


if __name__ == "__main__":
    main()