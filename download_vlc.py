import hashlib
import io
from pathlib import Path
import tempfile
import zipfile

import requests


VLC_VERSION = "3.0.21"
VLC_URL = f"https://download.videolan.org/pub/videolan/vlc/{VLC_VERSION}/win64/vlc-{VLC_VERSION}-win64.zip"
# Published by VideoLAN at VLC_URL + ".sha256". Update together with VLC_VERSION.
VLC_SHA256 = "a0b7ec02b50adf6417eed014fb8df50af39690505a4225b85b3dc2ed17d14843"


def install_verified(data, target):
    if hashlib.sha256(data).hexdigest() != VLC_SHA256:
        raise ValueError("VLC archive SHA-256 mismatch")

    prefix = f"vlc-{VLC_VERSION}/"
    required = {"libvlc.dll", "libvlccore.dll"}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = {}
        for entry in archive.infolist():
            if entry.is_dir() or not entry.filename.startswith(prefix):
                continue
            name = entry.filename[len(prefix):]
            if name in required or name.startswith("plugins/"):
                files[name] = entry
        if not required.issubset(files) or len(files) == len(required):
            raise ValueError("Incomplete VLC archive")

        # The repository already contains binaries. Check them against the
        # pinned archive instead of trusting the presence of libvlc.dll.
        if target.exists() and any(target.iterdir()):
            existing = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()}
            if existing != files.keys():
                raise ValueError(f"Unexpected or missing VLC files in {target}")
            for name, entry in files.items():
                if (target / name).read_bytes() != archive.read(entry):
                    raise ValueError(f"VLC file differs from verified archive: {name}")
            return

        with tempfile.TemporaryDirectory(dir=target.parent) as work:
            staged = Path(work) / "vlc"
            for name, entry in files.items():
                path = staged / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.read(entry))
            if target.exists():
                target.rmdir()
            staged.rename(target)


def download_vlc():
    target = Path(__file__).resolve().parent / "Retrogaming-Toolkit-AIO" / "vlc"
    print(f"Downloading VLC {VLC_VERSION} from {VLC_URL}...")
    response = requests.get(VLC_URL, timeout=(15, 120), allow_redirects=False)
    response.raise_for_status()
    if response.status_code != 200:
        raise ValueError(f"Unexpected VLC download status: {response.status_code}")
    install_verified(response.content, target)
    print(f"Verified VLC {VLC_VERSION} in {target}")


if __name__ == "__main__":
    download_vlc()
