import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import download_vlc as vlc


class DownloadTests(unittest.TestCase):
    def test_refuse_redirect(self):
        with patch.object(vlc.requests, "get") as get:
            get.return_value.status_code = 302
            with self.assertRaises(ValueError):
                vlc.download_vlc()
            self.assertTrue(get.call_args.args[0].startswith("https://"))
            self.assertFalse(get.call_args.kwargs["allow_redirects"])

    def test_check_before_extraction_and_verify_existing_files(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            for name in ("libvlc.dll", "libvlccore.dll", "plugins/audio/test.dll"):
                archive.writestr(f"vlc-{vlc.VLC_VERSION}/{name}", name)
        payload = data.getvalue()
        with tempfile.TemporaryDirectory() as work, patch.object(
            vlc, "VLC_SHA256", hashlib.sha256(payload).hexdigest()
        ):
            target = Path(work) / "vlc"
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                vlc.install_verified(payload + b"bad", target)
            self.assertFalse(target.exists())
            vlc.install_verified(payload, target)
            vlc.install_verified(payload, target)
            dll = target / "libvlc.dll"
            dll.write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "differs"):
                vlc.install_verified(payload, target)
            self.assertEqual(dll.read_bytes(), b"modified")


if __name__ == "__main__":
    unittest.main()
