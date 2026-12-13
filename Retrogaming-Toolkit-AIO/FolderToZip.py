import customtkinter as ctk
from tkinter import filedialog, messagebox
from pathlib import Path
from safe_batch import convert_batch
import zipfile

try: import theme
except: theme=None

ctk.set_appearance_mode("dark")

def write_checked_zip(source, staged):
    with zipfile.ZipFile(staged, "x", zipfile.ZIP_DEFLATED) as archive:
        archive.write(source, arcname=source.name)
    with zipfile.ZipFile(staged) as archive:
        if archive.namelist() != [source.name]:
            raise ValueError(f"Contenu ZIP inattendu : {source.name}")
        # Reading to EOF checks the CRC. Compare the bytes to the ROM as well.
        with archive.open(source.name) as member, source.open("rb") as original:
            while True:
                block = member.read(1024 * 1024)
                if block != original.read(1024 * 1024):
                    raise ValueError(f"ZIP différent de la ROM : {source.name}")
                if not block:
                    break


def compress_and_delete_roms(source_dir):
    try:
        if not source_dir or not Path(source_dir).is_dir():
            return messagebox.showerror("Erreur", "Dossier source invalide")
        jobs = [(p, p.with_suffix(".zip")) for p in Path(source_dir).iterdir()
                if p.is_file() and not p.name.lower().endswith(".zip")]
        count = convert_batch(jobs, write_checked_zip, True, lambda n: messagebox.askyesno(
            "Confirmation", f"Compresser {n} fichier(s) et supprimer les originaux après vérification ?",
            default="no"))
        if count is not None:
            messagebox.showinfo("Résultat", f"{count} fichier(s) compressé(s).")
    except Exception as exc:
        messagebox.showerror("Erreur", str(exc))


def main():
    root = ctk.CTk()
    if theme:
        theme.apply_theme(root, "Dossier ROM vers ZIP")
        acc = theme.COLOR_ACCENT_PRIMARY
    else:
        root.title("Dossier ROM vers ZIP")
        root.geometry("500x300")
        acc = "#1f6aa5"

    source_dir = ctk.StringVar()
    
    fr = ctk.CTkFrame(root, fg_color="transparent")
    fr.pack(padx=20, pady=20, fill="both", expand=True)

    ctk.CTkLabel(fr, text="Compresser fichiers en ZIP (individuel)", font=theme.get_font_title(16) if theme else ("Arial", 16, "bold")).pack(pady=10)
    
    ctk.CTkEntry(fr, textvariable=source_dir, width=350).pack(pady=10)
    ctk.CTkButton(fr, text="Parcourir", command=lambda: source_dir.set(filedialog.askdirectory()), fg_color=acc).pack(pady=5)
    
    ctk.CTkButton(fr, text="COMPRESSER & SUPPRIMER ORIGINAUX", command=lambda: compress_and_delete_roms(source_dir.get()), 
                  width=300, fg_color=theme.COLOR_ERROR if theme else "red").pack(pady=20)

    root.mainloop()

if __name__ == "__main__":
    main()
