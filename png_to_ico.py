from pathlib import Path
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, UnidentifiedImageError
import sv_ttk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DND_AVAILABLE = True
except ImportError:
    DND_AVAILABLE = False


class ImageConverterApp:
    PREVIEW_SIZE = (260, 260)
    OUTPUT_PREVIEW_SIZE = (220, 220)
    BATCH_THUMBNAIL_SIZE = (48, 48)
    SETTINGS_FILE = "image_converter_settings.json"

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Image Converter")
        self.root.geometry("1260x900")
        self.root.minsize(1100, 760)

        self.supported_formats = {
            "PNG": "png",
            "JPEG": "jpg",
            "BMP": "bmp",
            "GIF": "gif",
            "TIFF": "tiff",
            "WEBP": "webp",
            "ICO": "ico",
        }

        self.format_help = {
            "PNG": {
                "best_for": "Logos, UI graphics, screenshots, images with transparency",
                "pros": "Lossless quality, transparency support, sharp edges",
                "cons": "Can become larger than JPEG/WEBP for photos",
            },
            "JPEG": {
                "best_for": "Photos, web images, smaller file sizes",
                "pros": "Small files, widely supported",
                "cons": "Lossy compression, no transparency",
            },
            "BMP": {
                "best_for": "Simple uncompressed image storage, some legacy Windows workflows",
                "pros": "Very simple format, fast to read",
                "cons": "Large file sizes, limited practical use today",
            },
            "GIF": {
                "best_for": "Simple graphics and basic animations",
                "pros": "Widely supported, supports animation",
                "cons": "Limited to 256 colors, poor for high-quality photos",
            },
            "TIFF": {
                "best_for": "Archiving, print workflows, professional image work",
                "pros": "High quality, flexible, often used professionally",
                "cons": "Large files, not ideal for normal web use",
            },
            "WEBP": {
                "best_for": "Modern web images, good balance between quality and file size",
                "pros": "Very efficient compression, supports transparency",
                "cons": "Not as universal as PNG/JPEG in older workflows",
            },
            "ICO": {
                "best_for": "Application icons, Windows shortcuts, favicon-style icon sets",
                "pros": "Stores multiple icon sizes in one file",
                "cons": "Not meant for normal image viewing or photography",
            },
        }

        self.settings = self.load_settings()

        self.theme_var = tk.StringVar(value=self.settings.get("theme", "dark"))
        self.single_input_path = tk.StringVar()
        self.single_output_path = tk.StringVar()
        self.single_format_var = tk.StringVar(value=self.settings.get("last_format", "ICO"))

        self.batch_format_var = tk.StringVar(value=self.settings.get("last_batch_format", "PNG"))
        self.batch_output_folder_var = tk.StringVar(value=self.settings.get("last_batch_output_folder", ""))
        self.overwrite_mode_var = tk.StringVar(value=self.settings.get("overwrite_mode", "Rename"))

        self.status_var = tk.StringVar(value="Ready.")
        self.preview_info_var = tk.StringVar(value="No input image loaded")
        self.output_info_var = tk.StringVar(value="Output preview will appear here.")
        self.output_preview_info_var = tk.StringVar(value="No output preview available")
        self.batch_summary_var = tk.StringVar(value="Batch queue: 0 files")
        self.batch_progress_text_var = tk.StringVar(value="Progress: 0 / 0")

        self.jpeg_quality_var = tk.IntVar(value=self.settings.get("jpeg_quality", 100))
        self.webp_quality_var = tk.IntVar(value=self.settings.get("webp_quality", 90))
        self.batch_progress_var = tk.DoubleVar(value=0)

        self.preview_image_tk = None
        self.output_preview_image_tk = None
        self.batch_files = []
        self.batch_tree_item_to_path = {}
        self.batch_thumbnail_refs = []

        sv_ttk.set_theme(self.theme_var.get())

        self.set_window_icon()
        self.build_ui()

    # ---------- Settings ----------

    def load_settings(self) -> dict:
        settings_path = Path(__file__).with_name(self.SETTINGS_FILE)
        if settings_path.exists():
            try:
                return json.loads(settings_path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def save_settings(self) -> None:
        settings_path = Path(__file__).with_name(self.SETTINGS_FILE)

        data = {
            "theme": self.theme_var.get(),
            "last_format": self.single_format_var.get(),
            "last_batch_format": self.batch_format_var.get(),
            "last_input_folder": self.settings.get("last_input_folder", ""),
            "last_output_folder": self.settings.get("last_output_folder", ""),
            "last_batch_output_folder": self.batch_output_folder_var.get(),
            "jpeg_quality": int(self.jpeg_quality_var.get()),
            "webp_quality": int(self.webp_quality_var.get()),
            "overwrite_mode": self.overwrite_mode_var.get(),
        }

        try:
            settings_path.write_text(json.dumps(data, indent=4), encoding="utf-8")
        except Exception:
            pass

    # ---------- Window / Theme ----------

    def set_window_icon(self) -> None:
        try:
            icon_path = Path(__file__).with_name("image_converter.ico")
            if icon_path.exists():
                self.root.iconbitmap(default=str(icon_path))
        except Exception:
            pass

    def change_theme(self, event=None) -> None:
        sv_ttk.set_theme(self.theme_var.get())
        self.save_settings()
        self.set_status(f"Theme changed to {self.theme_var.get()}.")

    # ---------- UI ----------

    def build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=16)
        outer.pack(fill="both", expand=True)

        self.build_header(outer)
        self.build_notebook(outer)

        footer = ttk.Frame(outer)
        footer.pack(fill="x", pady=(12, 0))

        ttk.Label(footer, textvariable=self.status_var).pack(anchor="w")

    def build_header(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent)
        header.pack(fill="x", pady=(0, 10))

        left = ttk.Frame(header)
        left.pack(side="left", fill="x", expand=True)

        ttk.Label(
            left,
            text="Image Converter",
            font=("Segoe UI", 22, "bold"),
        ).pack(anchor="w")

        ttk.Label(
            left,
            text="Single conversion, batch conversion, thumbnails, progress tracking, overwrite handling, and drag-and-drop.",
        ).pack(anchor="w", pady=(4, 0))

        right = ttk.Frame(header)
        right.pack(side="right")

        ttk.Button(right, text="Format Info", command=self.show_format_info_dialog).pack(side="left", padx=(0, 12))

        ttk.Label(right, text="Theme").pack(side="left", padx=(0, 8))
        theme_combo = ttk.Combobox(
            right,
            textvariable=self.theme_var,
            values=["dark", "light"],
            state="readonly",
            width=8,
        )
        theme_combo.pack(side="left")
        theme_combo.bind("<<ComboboxSelected>>", self.change_theme)

    def build_notebook(self, parent: ttk.Frame) -> None:
        notebook = ttk.Notebook(parent)
        notebook.pack(fill="both", expand=True)

        self.single_tab = ttk.Frame(notebook, padding=14)
        self.batch_tab = ttk.Frame(notebook, padding=14)

        notebook.add(self.single_tab, text="Single")
        notebook.add(self.batch_tab, text="Batch")

        self.build_single_tab(self.single_tab)
        self.build_batch_tab(self.batch_tab)

    # ---------- Single tab ----------

    def build_single_tab(self, parent: ttk.Frame) -> None:
        left = ttk.Frame(parent)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        right = ttk.Frame(parent)
        right.pack(side="right", fill="y")

        form = ttk.LabelFrame(left, text="Single Conversion", padding=14)
        form.pack(fill="x")

        ttk.Label(form, text="Input image").grid(row=0, column=0, sticky="w", pady=(0, 8))
        ttk.Entry(form, textvariable=self.single_input_path).grid(
            row=0, column=1, sticky="ew", padx=(10, 10), pady=(0, 8)
        )
        ttk.Button(form, text="Browse...", command=self.browse_single_input).grid(
            row=0, column=2, sticky="ew", pady=(0, 8)
        )

        ttk.Label(form, text="Output format").grid(row=1, column=0, sticky="w", pady=(0, 8))

        format_row = ttk.Frame(form)
        format_row.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(0, 8))

        format_combo = ttk.Combobox(
            format_row,
            textvariable=self.single_format_var,
            values=list(self.supported_formats.keys()),
            state="readonly",
        )
        format_combo.pack(side="left", fill="x", expand=True)
        format_combo.bind("<<ComboboxSelected>>", self.on_single_format_changed)

        ttk.Button(format_row, text="Info", command=self.show_selected_format_info).pack(side="left", padx=(10, 0))

        ttk.Label(form, text="Save as").grid(row=2, column=0, sticky="w", pady=(0, 8))
        ttk.Entry(form, textvariable=self.single_output_path).grid(
            row=2, column=1, sticky="ew", padx=(10, 10), pady=(0, 8)
        )
        ttk.Button(form, text="Browse...", command=self.browse_single_output).grid(
            row=2, column=2, sticky="ew", pady=(0, 8)
        )

        quality_frame = ttk.LabelFrame(left, text="Quality", padding=14)
        quality_frame.pack(fill="x", pady=(10, 0))

        ttk.Label(quality_frame, text="JPEG quality").grid(row=0, column=0, sticky="w")
        self.jpeg_scale = ttk.Scale(
            quality_frame,
            from_=1,
            to=100,
            variable=self.jpeg_quality_var,
            command=self.on_quality_changed,
        )
        self.jpeg_scale.grid(row=0, column=1, sticky="ew", padx=(10, 10))
        self.jpeg_quality_label = ttk.Label(quality_frame, text=str(int(self.jpeg_quality_var.get())))
        self.jpeg_quality_label.grid(row=0, column=2, sticky="e")

        ttk.Label(quality_frame, text="WEBP quality").grid(row=1, column=0, sticky="w", pady=(10, 0))
        self.webp_scale = ttk.Scale(
            quality_frame,
            from_=1,
            to=100,
            variable=self.webp_quality_var,
            command=self.on_quality_changed,
        )
        self.webp_scale.grid(row=1, column=1, sticky="ew", padx=(10, 10), pady=(10, 0))
        self.webp_quality_label = ttk.Label(quality_frame, text=str(int(self.webp_quality_var.get())))
        self.webp_quality_label.grid(row=1, column=2, sticky="e", pady=(10, 0))

        button_row = ttk.Frame(left)
        button_row.pack(fill="x", pady=(10, 0))

        ttk.Button(button_row, text="Convert", command=self.convert_single_image).pack(side="left")
        ttk.Button(button_row, text="Clear", command=self.clear_single_fields).pack(side="left", padx=(10, 0))

        output_frame = ttk.LabelFrame(left, text="Output Preview", padding=14)
        output_frame.pack(fill="both", expand=True, pady=(10, 0))

        ttk.Label(
            output_frame,
            textvariable=self.output_info_var,
            justify="left",
            wraplength=680,
        ).pack(anchor="w")

        preview_panel = ttk.Frame(right)
        preview_panel.pack(fill="both", expand=True)

        input_preview_frame = ttk.LabelFrame(preview_panel, text="Input Preview", padding=14)
        input_preview_frame.pack(fill="x", expand=False)

        self.input_drop_zone = ttk.Frame(input_preview_frame, width=320, height=280)
        self.input_drop_zone.pack(fill="both", expand=False)
        self.input_drop_zone.pack_propagate(False)

        self.preview_label = ttk.Label(
            self.input_drop_zone,
            text="No input preview available",
            anchor="center",
            justify="center",
        )
        self.preview_label.pack(fill="both", expand=True)

        input_info_frame = ttk.LabelFrame(input_preview_frame, text="Input Details", padding=10)
        input_info_frame.pack(fill="x", pady=(12, 0))

        ttk.Label(
            input_info_frame,
            textvariable=self.preview_info_var,
            justify="left",
            wraplength=280,
        ).pack(anchor="w")

        output_preview_frame = ttk.LabelFrame(preview_panel, text="Output Preview Image", padding=14)
        output_preview_frame.pack(fill="x", expand=False, pady=(12, 0))

        self.output_preview_zone = ttk.Frame(output_preview_frame, width=320, height=240)
        self.output_preview_zone.pack(fill="both", expand=False)
        self.output_preview_zone.pack_propagate(False)

        self.output_preview_label = ttk.Label(
            self.output_preview_zone,
            text="No output preview available",
            anchor="center",
            justify="center",
        )
        self.output_preview_label.pack(fill="both", expand=True)

        output_image_info_frame = ttk.LabelFrame(output_preview_frame, text="Output Image Details", padding=10)
        output_image_info_frame.pack(fill="x", pady=(12, 0))

        ttk.Label(
            output_image_info_frame,
            textvariable=self.output_preview_info_var,
            justify="left",
            wraplength=280,
        ).pack(anchor="w")

        dnd_text = (
            "Drag and drop one image anywhere into the window."
            if DND_AVAILABLE
            else "Drag and drop disabled. Install tkinterdnd2 to enable it."
        )
        ttk.Label(preview_panel, text=dnd_text).pack(anchor="w", pady=(12, 0))

        form.columnconfigure(1, weight=1)
        quality_frame.columnconfigure(1, weight=1)

        if DND_AVAILABLE:
            self.enable_drag_and_drop()

        self.update_quality_visibility()
        self.update_output_preview_info()
        self.update_output_image_preview()

    # ---------- Batch tab ----------

    def build_batch_tab(self, parent: ttk.Frame) -> None:
        top = ttk.LabelFrame(parent, text="Batch Settings", padding=14)
        top.pack(fill="x")

        ttk.Label(top, text="Output format").grid(row=0, column=0, sticky="w", pady=(0, 8))
        batch_format_combo = ttk.Combobox(
            top,
            textvariable=self.batch_format_var,
            values=list(self.supported_formats.keys()),
            state="readonly",
        )
        batch_format_combo.grid(row=0, column=1, sticky="ew", padx=(10, 10), pady=(0, 8))
        batch_format_combo.bind("<<ComboboxSelected>>", self.on_batch_format_changed)

        ttk.Label(top, text="Output folder").grid(row=1, column=0, sticky="w", pady=(0, 8))
        ttk.Entry(top, textvariable=self.batch_output_folder_var).grid(
            row=1, column=1, sticky="ew", padx=(10, 10), pady=(0, 8)
        )
        ttk.Button(top, text="Browse...", command=self.browse_batch_output_folder).grid(
            row=1, column=2, sticky="ew", pady=(0, 8)
        )

        ttk.Label(top, text="If file exists").grid(row=2, column=0, sticky="w")
        overwrite_combo = ttk.Combobox(
            top,
            textvariable=self.overwrite_mode_var,
            values=["Skip", "Replace", "Rename"],
            state="readonly",
            width=12,
        )
        overwrite_combo.grid(row=2, column=1, sticky="w", padx=(10, 10))
        overwrite_combo.bind("<<ComboboxSelected>>", self.on_overwrite_mode_changed)

        top.columnconfigure(1, weight=1)

        middle = ttk.LabelFrame(parent, text="Batch Queue", padding=14)
        middle.pack(fill="both", expand=True, pady=(10, 0))

        actions = ttk.Frame(middle)
        actions.pack(fill="x")

        ttk.Button(actions, text="Add Files...", command=self.add_batch_files).pack(side="left")
        ttk.Button(actions, text="Remove Selected", command=self.remove_selected_batch_file).pack(side="left", padx=(10, 0))
        ttk.Button(actions, text="Clear Queue", command=self.clear_batch_files).pack(side="left", padx=(10, 0))
        ttk.Button(actions, text="Convert Batch", command=self.convert_batch_images).pack(side="left", padx=(10, 0))

        ttk.Label(middle, textvariable=self.batch_summary_var).pack(anchor="w", pady=(12, 8))

        tree_frame = ttk.Frame(middle)
        tree_frame.pack(fill="both", expand=True)

        columns = ("name", "folder", "size")
        self.batch_tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings", height=16)
        self.batch_tree.heading("#0", text="Preview")
        self.batch_tree.heading("name", text="File")
        self.batch_tree.heading("folder", text="Folder")
        self.batch_tree.heading("size", text="Size")

        self.batch_tree.column("#0", width=70, anchor="center", stretch=False)
        self.batch_tree.column("name", width=260, anchor="w")
        self.batch_tree.column("folder", width=520, anchor="w")
        self.batch_tree.column("size", width=100, anchor="e", stretch=False)

        tree_scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.batch_tree.yview)
        self.batch_tree.configure(yscrollcommand=tree_scrollbar.set)

        self.batch_tree.pack(side="left", fill="both", expand=True)
        tree_scrollbar.pack(side="right", fill="y")

        progress_frame = ttk.LabelFrame(parent, text="Batch Progress", padding=14)
        progress_frame.pack(fill="x", pady=(10, 0))

        self.batch_progressbar = ttk.Progressbar(
            progress_frame,
            variable=self.batch_progress_var,
            maximum=100,
            mode="determinate",
        )
        self.batch_progressbar.pack(fill="x")

        ttk.Label(progress_frame, textvariable=self.batch_progress_text_var).pack(anchor="w", pady=(8, 0))

    # ---------- Format info ----------

    def show_selected_format_info(self) -> None:
        selected_format = self.single_format_var.get().upper()
        self.show_format_info_dialog(selected_format)

    def show_format_info_dialog(self, selected_format: str | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Image Format Information")
        dialog.geometry("760x520")
        dialog.minsize(680, 460)
        dialog.transient(self.root)
        dialog.grab_set()

        try:
            icon_path = Path(__file__).with_name("image_converter.ico")
            if icon_path.exists():
                dialog.iconbitmap(default=str(icon_path))
        except Exception:
            pass

        container = ttk.Frame(dialog, padding=16)
        container.pack(fill="both", expand=True)

        top_row = ttk.Frame(container)
        top_row.pack(fill="x", pady=(0, 12))

        ttk.Label(
            top_row,
            text="Image Formats and Best Use Cases",
            font=("Segoe UI", 16, "bold"),
        ).pack(side="left")

        format_var = tk.StringVar(value=selected_format or "PNG")

        picker_row = ttk.Frame(container)
        picker_row.pack(fill="x", pady=(0, 12))

        ttk.Label(picker_row, text="Format").pack(side="left")
        format_combo = ttk.Combobox(
            picker_row,
            textvariable=format_var,
            values=list(self.supported_formats.keys()),
            state="readonly",
            width=12,
        )
        format_combo.pack(side="left", padx=(10, 0))

        text_frame = ttk.Frame(container)
        text_frame.pack(fill="both", expand=True)

        info_text = tk.Text(
            text_frame,
            wrap="word",
            padx=12,
            pady=12,
            relief="flat",
            borderwidth=0,
        )
        info_scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=info_text.yview)
        info_text.configure(yscrollcommand=info_scrollbar.set)

        info_text.pack(side="left", fill="both", expand=True)
        info_scrollbar.pack(side="right", fill="y")

        button_row = ttk.Frame(container)
        button_row.pack(fill="x", pady=(12, 0))

        ttk.Button(button_row, text="Close", command=dialog.destroy).pack(side="right")

        def refresh_text(event=None):
            chosen = format_var.get().upper()
            data = self.format_help.get(chosen, {})

            content = (
                f"{chosen}\n\n"
                f"Best used for:\n{data.get('best_for', '-')}\n\n"
                f"Advantages:\n{data.get('pros', '-')}\n\n"
                f"Limitations:\n{data.get('cons', '-')}\n"
            )

            info_text.configure(state="normal")
            info_text.delete("1.0", "end")
            info_text.insert("1.0", content)
            info_text.configure(state="disabled")

        format_combo.bind("<<ComboboxSelected>>", refresh_text)
        refresh_text()

    # ---------- Drag and drop ----------

    def enable_drag_and_drop(self) -> None:
        self.root.drop_target_register(DND_FILES)
        self.root.dnd_bind("<<Drop>>", self.handle_drop)

    def handle_drop(self, event) -> None:
        dropped_files = self.root.tk.splitlist(event.data)
        valid_files = [f for f in dropped_files if Path(f).is_file()]

        if not valid_files:
            return

        if len(valid_files) == 1:
            image_file = valid_files[0]
            self.single_input_path.set(image_file)
            self.update_single_output_suggestion()
            self.load_preview(image_file)
            self.set_status("Image loaded by drag and drop.")
            return

        added = 0
        for file_path in valid_files:
            if file_path not in self.batch_files:
                self.batch_files.append(file_path)
                self.insert_batch_tree_item(file_path)
                added += 1

        self.update_batch_summary()
        self.set_status(f"{added} files added to batch queue by drag and drop.")

    # ---------- Common helpers ----------

    def set_status(self, text: str) -> None:
        self.status_var.set(text)
        self.root.update_idletasks()

    def on_quality_changed(self, event=None) -> None:
        self.jpeg_quality_label.configure(text=str(int(self.jpeg_quality_var.get())))
        self.webp_quality_label.configure(text=str(int(self.webp_quality_var.get())))
        self.update_output_preview_info()
        self.update_output_image_preview()
        self.save_settings()

    def update_quality_visibility(self) -> None:
        selected_format = self.single_format_var.get().upper()

        jpeg_state = "normal" if selected_format == "JPEG" else "disabled"
        webp_state = "normal" if selected_format == "WEBP" else "disabled"

        self.jpeg_scale.configure(state=jpeg_state)
        self.webp_scale.configure(state=webp_state)

    def on_overwrite_mode_changed(self, event=None) -> None:
        self.save_settings()
        self.set_status(f"Overwrite mode set to {self.overwrite_mode_var.get()}.")

    def prepare_image_for_jpeg(self, image: Image.Image) -> Image.Image:
        if image.mode in ("RGBA", "LA", "P"):
            if image.mode == "P":
                image = image.convert("RGBA")

            background = Image.new("RGB", image.size, (255, 255, 255))
            alpha = image.getchannel("A") if "A" in image.getbands() else None
            background.paste(image, mask=alpha)
            return background

        return image.convert("RGB")

    def prepare_preview_output_image(self, image: Image.Image, selected_format: str) -> Image.Image:
        preview_image = image.copy()

        if selected_format == "JPEG":
            preview_image = self.prepare_image_for_jpeg(preview_image)

        if selected_format == "ICO":
            preview_image.thumbnail((256, 256))

        return preview_image

    def format_bytes(self, size_in_bytes: float) -> str:
        size = float(size_in_bytes)
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    def estimate_output_size(self, image: Image.Image, target_format: str) -> str:
        width, height = image.size
        pixels = width * height

        if target_format == "JPEG":
            q = max(1, int(self.jpeg_quality_var.get()))
            estimate = pixels * (0.08 + (101 - q) * 0.0025)
        elif target_format == "WEBP":
            q = max(1, int(self.webp_quality_var.get()))
            estimate = pixels * (0.05 + (101 - q) * 0.0018)
        elif target_format == "PNG":
            estimate = pixels * 0.35
        elif target_format == "BMP":
            estimate = pixels * 3
        elif target_format == "GIF":
            estimate = pixels * 0.10
        elif target_format == "TIFF":
            estimate = pixels * 0.8
        elif target_format == "ICO":
            estimate = 150000
        else:
            estimate = pixels * 0.25

        return self.format_bytes(estimate)

    def save_converted_image(self, input_file: str, output_file: str, selected_format: str) -> None:
        with Image.open(input_file) as img:
            converted_image = img.copy()
            save_kwargs = {}

            if selected_format == "JPEG":
                converted_image = self.prepare_image_for_jpeg(converted_image)
                save_kwargs["quality"] = int(self.jpeg_quality_var.get())
                save_kwargs["optimize"] = True

            elif selected_format == "WEBP":
                save_kwargs["quality"] = int(self.webp_quality_var.get())
                save_kwargs["method"] = 6

            if selected_format == "ICO":
                icon_sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
                converted_image.save(output_file, format="ICO", sizes=icon_sizes)
            else:
                converted_image.save(output_file, format=selected_format, **save_kwargs)

    def get_output_path_with_policy(self, output_path: Path):
        mode = self.overwrite_mode_var.get()

        if not output_path.exists():
            return output_path

        if mode == "Skip":
            return None

        if mode == "Replace":
            return output_path

        if mode == "Rename":
            counter = 1
            while True:
                candidate = output_path.with_name(f"{output_path.stem}_{counter}{output_path.suffix}")
                if not candidate.exists():
                    return candidate
                counter += 1

        return output_path

    # ---------- Preview ----------

    def load_preview(self, image_path: str) -> None:
        try:
            with Image.open(image_path) as img:
                preview_image = img.copy()
                preview_image.thumbnail(self.PREVIEW_SIZE)

                self.preview_image_tk = ImageTk.PhotoImage(preview_image)
                self.preview_label.configure(image=self.preview_image_tk, text="")

                file_size = Path(image_path).stat().st_size

                self.preview_info_var.set(
                    "\n".join([
                        f"File: {Path(image_path).name}",
                        f"Format: {img.format}",
                        f"Mode: {img.mode}",
                        f"Dimensions: {img.size[0]} x {img.size[1]} px",
                        f"File size: {self.format_bytes(file_size)}",
                    ])
                )

                self.update_output_preview_info()
                self.update_output_image_preview()

        except UnidentifiedImageError:
            self.clear_preview()
            self.preview_info_var.set("The selected file is not a valid image.")
            self.set_status("Invalid image file.")
        except FileNotFoundError:
            self.clear_preview()
            self.preview_info_var.set("The selected file could not be found.")
            self.set_status("Input file not found.")
        except Exception as exc:
            self.clear_preview()
            self.preview_info_var.set(f"Preview error:\n{exc}")
            self.set_status("Could not load preview.")

    def clear_preview(self) -> None:
        self.preview_image_tk = None
        self.preview_label.configure(image="", text="No input preview available")

    def clear_output_preview(self) -> None:
        self.output_preview_image_tk = None
        self.output_preview_label.configure(image="", text="No output preview available")
        self.output_preview_info_var.set("No output preview available")

    def update_output_preview_info(self) -> None:
        input_file = self.single_input_path.get().strip()
        output_file = self.single_output_path.get().strip()
        selected_format = self.single_format_var.get().upper()

        if not input_file or not Path(input_file).exists():
            self.output_info_var.set("Output preview will appear here.")
            return

        try:
            with Image.open(input_file) as img:
                lines = [
                    f"Target format: {selected_format}",
                    f"Output file: {Path(output_file).name if output_file else 'Not selected'}",
                    f"Estimated size: {self.estimate_output_size(img, selected_format)}",
                ]

                if selected_format == "JPEG":
                    lines.append(f"JPEG quality: {int(self.jpeg_quality_var.get())}")
                    lines.append("Transparency will be replaced with a white background.")

                if selected_format == "WEBP":
                    lines.append(f"WEBP quality: {int(self.webp_quality_var.get())}")

                if selected_format == "ICO":
                    lines.append("Included icon sizes: 16, 32, 48, 64, 128, 256 px")

                self.output_info_var.set("\n".join(lines))

        except Exception as exc:
            self.output_info_var.set(f"Could not build output preview:\n{exc}")

    def update_output_image_preview(self) -> None:
        input_file = self.single_input_path.get().strip()
        selected_format = self.single_format_var.get().upper()

        if not input_file or not Path(input_file).exists():
            self.clear_output_preview()
            return

        try:
            with Image.open(input_file) as img:
                preview_output = self.prepare_preview_output_image(img, selected_format)
                preview_output.thumbnail(self.OUTPUT_PREVIEW_SIZE)

                self.output_preview_image_tk = ImageTk.PhotoImage(preview_output)
                self.output_preview_label.configure(image=self.output_preview_image_tk, text="")

                output_lines = [
                    f"Format preview: {selected_format}",
                    f"Simulated dimensions: {preview_output.size[0]} x {preview_output.size[1]} px",
                ]

                if selected_format == "JPEG":
                    output_lines.append("Transparency preview: white background")

                if selected_format == "ICO":
                    output_lines.append("Preview simulates icon output")

                self.output_preview_info_var.set("\n".join(output_lines))

        except Exception as exc:
            self.clear_output_preview()
            self.output_preview_info_var.set(f"Could not create output preview:\n{exc}")

    # ---------- Single actions ----------

    def browse_single_input(self) -> None:
        initial_dir = self.settings.get("last_input_folder", "")

        filetypes = [
            ("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.webp *.ico"),
            ("All files", "*.*"),
        ]

        selected_file = filedialog.askopenfilename(
            title="Select input image",
            filetypes=filetypes,
            initialdir=initial_dir if initial_dir else None,
        )

        if not selected_file:
            return

        self.single_input_path.set(selected_file)
        self.settings["last_input_folder"] = str(Path(selected_file).parent)
        self.update_single_output_suggestion()
        self.load_preview(selected_file)
        self.save_settings()
        self.set_status("Input image selected.")

    def browse_single_output(self) -> None:
        selected_format = self.single_format_var.get().upper()
        extension = self.supported_formats[selected_format]

        initial_name = "output"
        if self.single_input_path.get().strip():
            initial_name = Path(self.single_input_path.get()).stem

        initial_dir = self.settings.get("last_output_folder", "")

        selected_file = filedialog.asksaveasfilename(
            title="Save converted image",
            defaultextension=f".{extension}",
            initialfile=f"{initial_name}.{extension}",
            initialdir=initial_dir if initial_dir else None,
            filetypes=[(f"{selected_format} files", f"*.{extension}"), ("All files", "*.*")],
        )

        if not selected_file:
            return

        self.single_output_path.set(selected_file)
        self.settings["last_output_folder"] = str(Path(selected_file).parent)
        self.update_output_preview_info()
        self.update_output_image_preview()
        self.save_settings()

    def on_single_format_changed(self, event=None) -> None:
        self.update_single_output_suggestion()
        self.update_quality_visibility()
        self.update_output_preview_info()
        self.update_output_image_preview()
        self.save_settings()

    def update_single_output_suggestion(self) -> None:
        input_file = self.single_input_path.get().strip()
        if not input_file:
            self.single_output_path.set("")
            self.output_info_var.set("Output preview will appear here.")
            self.clear_output_preview()
            return

        extension = self.supported_formats[self.single_format_var.get().upper()]
        suggested_path = str(Path(input_file).with_suffix(f".{extension}"))
        self.single_output_path.set(suggested_path)
        self.update_output_preview_info()
        self.update_output_image_preview()

    def validate_single_paths(self, input_file: str, output_file: str) -> None:
        if not input_file:
            raise ValueError("Please select an input image.")

        if not output_file:
            raise ValueError("Please choose where to save the converted image.")

        if not Path(input_file).exists():
            raise FileNotFoundError("The selected input file does not exist.")

        if not Path(output_file).parent.exists():
            raise FileNotFoundError("The selected output folder does not exist.")

    def convert_single_image(self) -> None:
        input_file = self.single_input_path.get().strip()
        output_file = self.single_output_path.get().strip()
        selected_format = self.single_format_var.get().upper()

        try:
            self.validate_single_paths(input_file, output_file)
            self.save_converted_image(input_file, output_file, selected_format)

            self.settings["last_output_folder"] = str(Path(output_file).parent)
            self.save_settings()

            self.set_status(f"Conversion completed: {output_file}")
            messagebox.showinfo("Success", f"Image converted successfully:\n{output_file}")

        except ValueError as exc:
            self.set_status(str(exc))
            messagebox.showwarning("Missing information", str(exc))
        except FileNotFoundError as exc:
            self.set_status(str(exc))
            messagebox.showerror("File error", str(exc))
        except PermissionError:
            self.set_status("Permission denied while saving the file.")
            messagebox.showerror("Permission error", "Permission denied while saving the file.")
        except UnidentifiedImageError:
            self.set_status("The selected file is not a supported image.")
            messagebox.showerror("Invalid image", "The selected file is not a supported or valid image.")
        except OSError as exc:
            self.set_status("Conversion failed due to a format or file issue.")
            messagebox.showerror("Conversion error", f"Could not convert the image:\n{exc}")
        except Exception as exc:
            self.set_status("Unexpected error.")
            messagebox.showerror("Unexpected error", f"Something went wrong:\n{exc}")

    def clear_single_fields(self) -> None:
        self.single_input_path.set("")
        self.single_output_path.set("")
        self.preview_info_var.set("No input image loaded")
        self.output_info_var.set("Output preview will appear here.")
        self.clear_preview()
        self.clear_output_preview()
        self.set_status("Single conversion fields cleared.")

    # ---------- Batch thumbnails ----------

    def create_batch_thumbnail(self, image_path: str):
        try:
            with Image.open(image_path) as img:
                thumb = img.copy()
                thumb.thumbnail(self.BATCH_THUMBNAIL_SIZE)
                thumb_image = ImageTk.PhotoImage(thumb)
                self.batch_thumbnail_refs.append(thumb_image)
                return thumb_image
        except Exception:
            return None

    def insert_batch_tree_item(self, file_path: str) -> None:
        path_obj = Path(file_path)
        size_text = self.format_bytes(path_obj.stat().st_size) if path_obj.exists() else "-"
        thumb = self.create_batch_thumbnail(file_path)

        item_id = self.batch_tree.insert(
            "",
            "end",
            text="",
            image=thumb,
            values=(path_obj.name, str(path_obj.parent), size_text),
        )
        self.batch_tree_item_to_path[item_id] = file_path

    # ---------- Batch actions ----------

    def on_batch_format_changed(self, event=None) -> None:
        self.save_settings()
        self.set_status(f"Batch format changed to {self.batch_format_var.get()}.")

    def browse_batch_output_folder(self) -> None:
        initial_dir = self.batch_output_folder_var.get().strip() or self.settings.get("last_batch_output_folder", "")

        selected_folder = filedialog.askdirectory(
            title="Select batch output folder",
            initialdir=initial_dir if initial_dir else None,
        )

        if not selected_folder:
            return

        self.batch_output_folder_var.set(selected_folder)
        self.save_settings()

    def add_batch_files(self) -> None:
        initial_dir = self.settings.get("last_input_folder", "")

        filetypes = [
            ("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.webp *.ico"),
            ("All files", "*.*"),
        ]

        files = filedialog.askopenfilenames(
            title="Select images for batch conversion",
            filetypes=filetypes,
            initialdir=initial_dir if initial_dir else None,
        )

        if not files:
            return

        for file_path in files:
            if file_path not in self.batch_files:
                self.batch_files.append(file_path)
                self.insert_batch_tree_item(file_path)

        self.settings["last_input_folder"] = str(Path(files[0]).parent)
        self.update_batch_summary()
        self.save_settings()
        self.set_status("Files added to batch queue.")

    def remove_selected_batch_file(self) -> None:
        selected_items = self.batch_tree.selection()
        if not selected_items:
            return

        for item_id in selected_items:
            file_path = self.batch_tree_item_to_path.pop(item_id, None)
            if file_path in self.batch_files:
                self.batch_files.remove(file_path)
            self.batch_tree.delete(item_id)

        self.update_batch_summary()
        self.set_status("Selected batch item removed.")

    def clear_batch_files(self) -> None:
        self.batch_files.clear()
        self.batch_tree_item_to_path.clear()
        self.batch_thumbnail_refs.clear()

        for item in self.batch_tree.get_children():
            self.batch_tree.delete(item)

        self.update_batch_summary()
        self.reset_batch_progress()
        self.set_status("Batch queue cleared.")

    def update_batch_summary(self) -> None:
        self.batch_summary_var.set(f"Batch queue: {len(self.batch_files)} files")

    def reset_batch_progress(self) -> None:
        self.batch_progress_var.set(0)
        self.batch_progress_text_var.set("Progress: 0 / 0")

    def update_batch_progress(self, current: int, total: int) -> None:
        percent = (current / total * 100) if total else 0
        self.batch_progress_var.set(percent)
        self.batch_progress_text_var.set(f"Progress: {current} / {total}")
        self.root.update_idletasks()

    def convert_batch_images(self) -> None:
        if not self.batch_files:
            messagebox.showwarning("No files", "Please add files to the batch queue first.")
            return

        output_folder = self.batch_output_folder_var.get().strip()
        if not output_folder:
            messagebox.showwarning("Missing folder", "Please select an output folder for batch conversion.")
            return

        output_folder_path = Path(output_folder)
        if not output_folder_path.exists():
            messagebox.showerror("Folder error", "The selected batch output folder does not exist.")
            return

        selected_format = self.batch_format_var.get().upper()
        extension = self.supported_formats[selected_format]

        success_count = 0
        skipped_count = 0
        failed_files = []
        total = len(self.batch_files)

        self.batch_progress_var.set(0)
        self.batch_progress_text_var.set(f"Progress: 0 / {total}")

        for index, input_file in enumerate(self.batch_files, start=1):
            input_path = Path(input_file)

            try:
                base_output = output_folder_path / f"{input_path.stem}.{extension}"
                final_output = self.get_output_path_with_policy(base_output)

                if final_output is None:
                    skipped_count += 1
                    self.update_batch_progress(index, total)
                    continue

                self.save_converted_image(str(input_path), str(final_output), selected_format)
                success_count += 1

            except Exception as exc:
                failed_files.append(f"{input_file} -> {exc}")

            self.update_batch_progress(index, total)
            self.set_status(f"Converting batch images... {index}/{total}")

        self.save_settings()

        if failed_files:
            self.set_status(
                f"Batch completed with issues. Converted: {success_count}, Skipped: {skipped_count}, Failed: {len(failed_files)}"
            )
            messagebox.showwarning(
                "Batch completed",
                f"Converted: {success_count}\nSkipped: {skipped_count}\nFailed: {len(failed_files)}\n\nFirst error:\n{failed_files[0]}"
            )
        else:
            self.set_status(
                f"Batch conversion completed. Converted: {success_count}, Skipped: {skipped_count}"
            )
            messagebox.showinfo(
                "Batch completed",
                f"Converted: {success_count}\nSkipped: {skipped_count}"
            )

    # ---------- Run ----------

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    if DND_AVAILABLE:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()

    app = ImageConverterApp(root)
    app.run()