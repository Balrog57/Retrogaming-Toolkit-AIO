import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import customtkinter as ctk
from pathlib import Path
from safe_batch import convert_batch
from PIL import Image

try: import theme
except: theme=None

ctk.set_appearance_mode("dark")

def write_checked_image(source, staged):
    with Image.open(source) as img:
        size = img.size
        if staged.suffix.lower() in (".jpeg", ".jpg") and img.mode in ("RGBA", "LA"):
            img = img.convert("RGB")
        with staged.open("xb") as stream:
            img.save(stream, format=Image.registered_extensions()[staged.suffix])
    with Image.open(staged) as check:
        check.load()
        if check.size != size:
            raise ValueError(f"Dimensions incorrectes : {source.name}")


def convert_images(root, input_dir, output_dir, input_fmt, output_fmt, delete_originals):
    try:
        if not input_dir or not output_dir:
            return messagebox.showerror("Erreur", "Dossiers requis")
        formats = {"jpeg": (".jpeg", ".jpg"), "tiff": (".tiff", ".tif")}
        extensions = formats.get(input_fmt.lower(), ("." + input_fmt.lower(),))
        jobs = [(p, Path(output_dir) / (p.stem + "." + output_fmt.lower()))
                for p in Path(input_dir).iterdir()
                if p.is_file() and p.suffix.lower() in extensions]
        if not jobs:
            return messagebox.showinfo("Info", "Aucune image trouvée.")
        count = convert_batch(jobs, write_checked_image, delete_originals, lambda n: messagebox.askyesno(
            "Confirmation", f"Convertir {n} image(s) et supprimer les originaux après vérification ?",
            default="no"))
        if count is not None:
            messagebox.showinfo("Succès", f"{count} image(s) convertie(s).")
    except Exception as exc:
        messagebox.showerror("Erreur", str(exc))


def main():
    root = ctk.CTk()
    if theme:
        theme.apply_theme(root, "Convertisseur d'Images")
        acc = theme.COLOR_ACCENT_PRIMARY
    else:
        root.title("Convertisseur d'Images")
        acc = "#1f6aa5"

    fr = ctk.CTkFrame(root, fg_color="transparent")
    fr.pack(padx=20, pady=20)

    # Input
    ctk.CTkLabel(fr, text="Dossier d'entrée:").grid(row=0, column=0, sticky="w")
    entry_in = ctk.CTkEntry(fr, width=300)
    entry_in.grid(row=0, column=1, padx=5, pady=5)
    ctk.CTkButton(fr, text="...", width=40, command=lambda: entry_in.insert(0, filedialog.askdirectory()), fg_color=acc).grid(row=0, column=2)

    # Output
    ctk.CTkLabel(fr, text="Dossier de sortie:").grid(row=1, column=0, sticky="w")
    entry_out = ctk.CTkEntry(fr, width=300)
    entry_out.grid(row=1, column=1, padx=5, pady=5)
    ctk.CTkButton(fr, text="...", width=40, command=lambda: entry_out.insert(0, filedialog.askdirectory()), fg_color=acc).grid(row=1, column=2)

    # Formats
    ctk.CTkLabel(fr, text="Format Entrée:").grid(row=2, column=0, sticky="w")
    fmt_in = ctk.CTkOptionMenu(fr, values=["webp", "jpeg", "png", "tiff", "bmp", "gif", "ppm", "pgm", "pbm", "pnm"], fg_color=acc)
    fmt_in.grid(row=2, column=1, padx=5, pady=5, sticky="ew")

    ctk.CTkLabel(fr, text="Format Sortie:").grid(row=3, column=0, sticky="w")
    fmt_out = ctk.CTkOptionMenu(fr, values=["jpeg", "png", "tiff", "bmp", "gif", "ppm", "pgm", "pbm", "pnm", "webp"], fg_color=acc)
    fmt_out.grid(row=3, column=1, padx=5, pady=5, sticky="ew")
    fmt_out.set("png")

    del_var = ctk.BooleanVar()
    ctk.CTkCheckBox(fr, text="Supprimer originaux", variable=del_var, fg_color=acc).grid(row=4, column=0, columnspan=3, pady=10)

    ctk.CTkButton(root, text="CONVERTIR", command=lambda: convert_images(root, entry_in.get(), entry_out.get(), fmt_in.get(), fmt_out.get(), del_var.get()), width=200, fg_color=theme.COLOR_SUCCESS if theme else "green").pack(pady=10)

    root.mainloop()

if __name__ == "__main__":
    main()