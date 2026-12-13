"""All jobs use one input directory and one destination directory."""
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def publish_new(staged, destination):
    if os.name == "nt":
        os.rename(staged, destination)  # Windows refuses an existing target
    else:
        os.link(staged, destination)


def convert_batch(jobs, write_checked, delete, confirm):
    if not jobs:
        return 0
    targets = set()
    for source, target in jobs:
        key = str(target.resolve()).casefold()
        if key in targets or os.path.lexists(target) or source.is_symlink():
            raise FileExistsError(f"Collision ou lien symbolique, lot refusé : {target}")
        targets.add(key)
    if delete and not confirm(len(jobs)):
        return None

    destination = jobs[0][1].parent
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination, ignore_cleanup_errors=True) as work:
        staged = [Path(work) / target.name for _, target in jobs]
        with ThreadPoolExecutor() as pool:
            list(pool.map(write_checked, (src for src, _ in jobs), staged))

        published = []
        moved = []
        backup = None
        try:
            for path, (_, target) in zip(staged, jobs):
                publish_new(path, target)
                published.append(target)
            if delete:
                # Keep every original recoverable until the last move succeeds.
                backup = Path(tempfile.mkdtemp(dir=jobs[0][0].parent))
                for source, _ in jobs:
                    saved = backup / source.name
                    source.rename(saved)
                    moved.append((saved, source))
        except BaseException:
            for saved, source in reversed(moved):
                saved.rename(source)
            for target in published:
                target.unlink()
            if backup:
                backup.rmdir()
            raise

        if backup:
            try:
                for saved, _ in moved:
                    saved.unlink()
                backup.rmdir()
            except OSError as exc:
                raise RuntimeError(f"Sorties validées. Originaux restants dans {backup}") from exc
    return len(jobs)
