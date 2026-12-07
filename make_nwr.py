"""Builds the DeerNWR prototype:  python make_nwr.py  ->  ../deernwr.zip   (reuses DeerDec's SAME, voice and Icecast code)"""
import os
import shutil
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "deernwr.zip")
REUSE = ["same.py", "defs.py", "models.py", "eventcodes.py", "tts.py", "tts_worker.py", "streamer.py"]
MONITOR_STUB = '''import os
import shutil


def find_ffmpeg(path="ffmpeg"):
    """ffmpeg for the Icecast stream: the configured path, the PATH, next to the program, or imageio-ffmpeg."""
    for c in (path, shutil.which(path or "ffmpeg"), shutil.which("ffmpeg"), "ffmpeg.exe", os.path.join(os.getcwd(), "ffmpeg.exe")):
        if c and (os.path.isfile(c) or shutil.which(c)):
            return shutil.which(c) or c
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None
'''
README = open(os.path.join(HERE, "nwr", "README.md"), encoding="utf-8").read()


def main():
    tmp = tempfile.mkdtemp()
    root = os.path.join(tmp, "deernwr")
    shutil.copytree(os.path.join(HERE, "nwr"), root, ignore=shutil.ignore_patterns("__pycache__", "README.md"))
    os.makedirs(os.path.join(root, "endec"))
    open(os.path.join(root, "endec", "__init__.py"), "w").close()
    for f in REUSE:
        shutil.copy(os.path.join(HERE, "endec", f), os.path.join(root, "endec", f))
    open(os.path.join(root, "endec", "monitor.py"), "w").write(MONITOR_STUB)
    open(os.path.join(root, "README.md"), "w", encoding="utf-8").write(README)
    open(os.path.join(root, "requirements.txt"), "w").write("numpy\nsounddevice\npyttsx3\nimageio-ffmpeg\n")
    for dp, _d, fs in os.walk(root):
        for f in fs:
            if f.endswith(".py"):
                compile(open(os.path.join(dp, f), encoding="utf-8").read(), f, "exec")
    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for dp, _d, fs in os.walk(root):
            for f in fs:
                p = os.path.join(dp, f)
                z.write(p, os.path.relpath(p, tmp))
    shutil.rmtree(tmp)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
