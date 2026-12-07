"""Runs in its own process (avoids Windows COM/thread problems):
   python tts_worker.py <text_file> <out.wav> <rate> [voice_hint]
   (the packaged DeerDec.exe runs it as:  DeerDec.exe --tts-worker <text_file> <out.wav> <rate> [voice_hint])"""
import sys


def main(argv):
    import pyttsx3
    text = open(argv[0], encoding="utf-8").read()
    out, rate = argv[1], int(argv[2])
    hint = argv[3].lower() if len(argv) > 3 else ""
    eng = pyttsx3.init()
    eng.setProperty("rate", rate)
    if hint:
        for v in eng.getProperty("voices"):
            if hint in v.name.lower():
                eng.setProperty("voice", v.id)
                break
    eng.save_to_file(text, out)
    eng.runAndWait()


if __name__ == "__main__":
    main(sys.argv[1:])
