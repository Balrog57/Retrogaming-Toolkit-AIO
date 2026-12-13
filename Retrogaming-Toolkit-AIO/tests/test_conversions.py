"""Run with python tests/test_conversions.py or --module test_conversions in an isolated install."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import traceback
import zipfile
from tkinter import messagebox

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image
import CHDManager as chd
import DolphinConvert as dolphin
import FolderToZip as rom
import ImageConvert as images
import utils


def snapshot(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir()}


def exercise(log):
    errors = []
    messagebox.showerror = lambda title, msg: errors.append(msg)
    messagebox.showinfo = lambda *args: None
    messagebox.askyesno = lambda *args, **kwargs: True
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name in ("Game.zip", "Other.ZIP"):
            with zipfile.ZipFile(folder / name, "x") as archive:
                archive.writestr("original", b"saved")
        before = snapshot(folder)
        rom.compress_and_delete_roms(tmp)
        assert before == snapshot(folder) and not errors
        log("ZIP uppercase preserved")
        source = folder / "Game.rom"
        source.write_bytes(b"payload")
        before = snapshot(folder)
        rom.compress_and_delete_roms(tmp)
        assert before == snapshot(folder) and "Collision" in errors.pop()
        log("ZIP existing preserved")
        source.rename(folder / "New.rom")
        (folder / "New.bin").write_bytes(b"second")
        before = snapshot(folder)
        rom.compress_and_delete_roms(tmp)
        assert before == snapshot(folder) and "Collision" in errors.pop()
        (folder / "New.bin").rename(folder / "Second.bin")
        before = snapshot(folder)
        messagebox.askyesno = lambda *args, **kwargs: False
        rom.compress_and_delete_roms(tmp)
        assert before == snapshot(folder) and not errors
        messagebox.askyesno = lambda *args, **kwargs: True
        if os.name == "nt":
            locked = folder / "Second.bin"
            locked.chmod(0o444)
            try:
                rom.compress_and_delete_roms(tmp)
                assert before == snapshot(folder) and "lecture seule" in errors.pop()
                log("Windows read-only source preserved")
            finally:
                locked.chmod(0o666)
        write = zipfile.ZipFile.write

        def corrupt(archive, filename, arcname):
            archive.writestr(arcname, b"wrong")

        try:
            zipfile.ZipFile.write = corrupt
            rom.compress_and_delete_roms(tmp)
        finally:
            zipfile.ZipFile.write = write
        assert before == snapshot(folder) and "différent" in errors.pop()
        rename = Path.rename

        def fail_second(path, dest):
            if path.name == "Second.bin" and path.parent == folder:
                raise PermissionError("locked")
            return rename(path, dest)

        try:
            Path.rename = fail_second
            rom.compress_and_delete_roms(tmp)
        finally:
            Path.rename = rename
        assert before == snapshot(folder) and "locked" in errors.pop()
        log("ZIP duplicate, cancellation, wrong payload and locked source preserved")
        rom.compress_and_delete_roms(tmp)
        for name in ("New.rom", "Second.bin"):
            assert not (folder / name).exists()
            with zipfile.ZipFile((folder / name).with_suffix(".zip")) as z:
                assert z.namelist() == [name] and z.read(name) == before[name]
        assert not errors
        log("ZIP verified conversion OK")

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name, color in (("x.jpg", "red"), ("x.jpeg", "blue")):
            Image.new("RGB", (4, 4), color).save(folder / name)
        before = snapshot(folder)
        images.convert_images(None, tmp, tmp, "jpeg", "png", True)
        assert snapshot(folder) == before and "Collision" in errors.pop()
        (folder / "x.jpg").rename(folder / "y.jpg")
        images.convert_images(None, tmp, tmp, "jpeg", "png", True)
        assert not errors and set(snapshot(folder)) == {"x.png", "y.png"}
        assert (folder / "x.png").read_bytes() != (folder / "y.png").read_bytes()
        log("ImageConvert duplicate preserved and distinct conversion OK")

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        data = bytearray(2048000)
        data[28:32] = bytes.fromhex("c2339f3d")
        path = folder / "discs.zip"
        with zipfile.ZipFile(path, "x") as archive:
            archive.writestr("Disc1.iso", data)
            archive.writestr("sub/Disc2.iso", bytes(len(data)))
        original = path.read_bytes()
        gui = chd.CHDmanGUI.__new__(chd.CHDmanGUI)
        gui.is_running, gui.is_paused = True, False
        gui.processes_lock = threading.Lock()
        gui.current_processes = set()
        gui.update_status = lambda msg: None
        result = gui.process_task({"type": "archive", "path": str(path)}, tmp,
                                  "Convertir vers CHD", False, 1, utils.get_binary_path("7za.exe"), True)
        assert result["stats"]["converted"] == result["stats"]["verified"] == 2, result
        assert path.read_bytes() == original and result["stats"]["failed"] == 0
        assert (folder / "Disc1.chd").read_bytes() != (folder / "Disc2.chd").read_bytes()
        log("CHD 7za + chdman 2 converted and verified")
        iso = folder / "bad.iso"
        iso.write_bytes(data)
        proc = subprocess.run([utils.get_binary_path("DolphinTool.exe"), "verify", f"--input={iso}"],
                              capture_output=True, text=True, check=True)
        assert "Problems Found: Yes" in proc.stdout + proc.stderr
        stats, problems = dolphin.verify_files([{"display": iso.name}], lambda *a: None,
                                               lambda task: (proc.stdout, proc.stderr), threading.Event())
        assert stats["verified"] == 0 and stats["failed"] == 1 and "Problems Found: Yes" in problems[0]
        dolphin.check_verification("Problems Found: No", "")
        log("DolphinTool exit 0 Problems Found Yes -> 0 verified, 1 failed. No accepted")


def main():
    report = Path(os.environ.get("TOOLKIT_TEST_REPORT", "conversion-test.log"))
    with report.open("w", encoding="utf8") as file:
        try:
            print(sys.executable, rom.__file__, file=file)
            exercise(lambda msg: print(msg, file=file, flush=True))
            print("PASS", file=file)
        except Exception:
            traceback.print_exc(file=file)
            raise


if __name__ == "__main__":
    main()
