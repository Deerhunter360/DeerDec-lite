"""Deletes old audio clips so a folder cannot fill the disk."""
import glob
import os
import time


def prune(folder, days=0, max_mb=0, patterns=("*.wav", "*.mp3"), keep=(), log=None):
    """Delete clips in `folder` older than `days` (0 = no age limit), then the oldest ones until the folder is under
    `max_mb` megabytes (0 = no size limit). Only files matching `patterns` directly inside the folder are touched.
    Files whose name starts with any prefix in `keep` are never deleted. Returns (files deleted, bytes freed)."""
    files = []
    for pat in patterns:
        for p in glob.glob(os.path.join(folder, pat)):
            try:
                if os.path.isfile(p) and not os.path.basename(p).startswith(tuple(keep) or ("\0",)):
                    st = os.stat(p)
                    files.append((st.st_mtime, st.st_size, p))
            except OSError:
                pass
    files.sort()                                         # oldest first
    gone, freed = [], 0
    if days and days > 0:
        cut = time.time() - days * 86400
        gone += [f for f in files if f[0] < cut]
    rest = [f for f in files if f not in gone]
    if max_mb and max_mb > 0:
        total = sum(f[1] for f in rest)
        while rest and total > max_mb * 1024 * 1024:
            f = rest.pop(0)
            total -= f[1]
            gone.append(f)
    n = 0
    for _t, size, p in gone:
        try:
            os.remove(p)
            n += 1
            freed += size
        except OSError:
            pass
    if n and log:
        log(f"Cleanup: deleted {n} old clip(s) from {os.path.basename(folder) or folder} ({freed / 1048576:.1f} MB)")
    return n, freed
