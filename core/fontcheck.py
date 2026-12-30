"""Compare native Qt 5.9.1 raster output against direct Unicode, without a window."""
import ctypes as ct
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
import json
sys.path.insert(0,'C:/Cadence174ZH')
from constraint_display import cm
df=Path(__file__).parent/'fonts'
info=json.loads((df/'fonts.json').read_text('utf8'))[sys.argv[1]]
FONT=df/info['file']
FAMILY=info['family']
def labels():return dict(info['captions'])

BIN = cm.ROOT / "tools/bin"
os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(cm.ROOT / "tools/Qt/v5/64bit/plugins/platforms")
os.environ["QT_QPA_PLATFORM"] = "windows" if "--windows" in sys.argv else "offscreen"
dll_dir = os.add_dll_directory(str(BIN))
core, gui, widgets = [ct.CDLL(str(BIN / ("cdsQt5" + s + ".dll"))) for s in ("Core", "Gui", "Widgets")]
P, I = ct.c_void_p, ct.c_int


def api(lib, name, ret, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = ret, args
    return f


def storage():
    return ct.create_string_buffer(4096)


def string(s):
    out = storage()
    api(core, "?fromUtf16@QString@@SA?AV1@PEBGH@Z", P, P, ct.c_wchar_p, I)(out, s, len(s))
    return out


def font(family):
    out = storage()
    api(gui, "??0QFont@@QEAA@AEBVQString@@HH_N@Z", P, P, P, I, I, ct.c_bool)(
        out, string(family), 12, 50, False)
    return out


def pixels(face, text):
    img, painter = storage(), storage()
    api(gui, "??0QImage@@QEAA@HHW4Format@0@@Z", P, P, I, I, I)(img, 1200, 48, 4)
    api(gui, "?fill@QImage@@QEAAXI@Z", None, P, ct.c_uint)(img, 0xffffffff)
    api(gui, "??0QPainter@@QEAA@PEAVQPaintDevice@@@Z", P, P, P)(painter, img)
    api(gui, "?setFont@QPainter@@QEAAXAEBVQFont@@@Z", None, P, P)(painter, face)
    api(gui, "?drawText@QPainter@@QEAAXHHAEBVQString@@@Z", None, P, I, I, P)(painter, 8, 32, string(text))
    api(gui, "??1QPainter@@QEAA@XZ", None, P)(painter)
    bits = api(gui, "?constBits@QImage@@QEBAPEBEXZ", P, P)(img)
    result = ct.string_at(bits, 1200 * 48 * 4)
    api(gui, "??1QImage@@UEAA@XZ", None, P)(img)
    return result


def run():
    app = storage()
    argc = I(1)
    argv = (ct.c_char_p * 2)(b"cm-font-check", None)
    api(widgets, "??0QApplication@@QEAA@AEAHPEAPEADH@Z", P, P, P, P, I)(app, ct.byref(argc), argv, 0x050901)
    base = TTFont(FONT)
    del base["GSUB"]
    for n in base["name"].names:
        if n.nameID in (1, 3, 4, 6):
            n.string = "CM174Reference".encode(n.getEncoding())
    with TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        ref = Path(temp) / "reference.ttf"
        base.save(ref)
        add = api(gui, "?addApplicationFont@QFontDatabase@@SAHAEBVQString@@@Z", I, P)
        for f in ((ref,) if "--installed" in sys.argv else (FONT, ref)):
            if add(string(str(f))) < 0:
                raise ValueError("Font not loaded: " + str(f))
        face, reference = font(FAMILY), font("CM174Reference")
        if pixels(reference, "Electrical") == pixels(reference, "电气约束 (Electrical)"):
            raise ValueError("Invalid control raster")
        failures = []
        fixtures = labels()
        identifiers = ("Net_1", "NetA", "Pin_3", "Via1", "FileName", "MoveCopy", "PinVia",
                       "NetPinVia", "TestVia", "Pin.brd", "MinWidth", "Persistent snapXYZ")
        fixtures.update({text: text for text in identifiers})
        if sys.argv[1]=='Popup':
            fixtures.update({"Snap Offset (0.0 0.0)...": "捕捉偏移 (0.0 0.0)...",
                             "Persistent snap (Pin)": "持续捕捉 (Pin)"})
        for en, zh in fixtures.items():
            actual, expected = pixels(face, en), pixels(reference, zh)
            if actual != expected or expected.count(b"\xff") == len(expected):
                failures.append(en)
        print(FAMILY, "Qt comparisons:", len(fixtures), "failed:", len(failures), failures[:30], flush=True)
        return bool(failures)


if __name__ == "__main__":
    sys.exit(run())
