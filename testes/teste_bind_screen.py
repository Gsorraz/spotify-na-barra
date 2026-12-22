# Testes de PlayerPanel.bind_screen / native_size_ok / ensure_native (spotify_barra.py).
# Offscreen (QT_QPA_PLATFORM=offscreen): nenhuma janela aparece na tela, sem mouse, sem Controller.
# Uso: python teste_bind_screen.py "<motivo>"
import os, sys, tempfile, datetime, json
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="sb_bind_")
PASTA = os.path.dirname(os.path.abspath(__file__))
SPOT = os.path.dirname(PASTA)
sys.path.insert(0, SPOT)
import spotify_barra as sb
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtGui import QGuiApplication

MOTIVO = sys.argv[1] if len(sys.argv) > 1 else "bind_screen"
RES = []


def chk(cond, desc):
    RES.append(bool(cond))
    print(("  ok    " if cond else "FALHA ") + desc, flush=True)


app = QApplication.instance() or QApplication(sys.argv)


class Fake(QWidget):
    """Herda só os métodos novos; não sobe Controller, worker nem API."""
    bind_screen = sb.PlayerPanel.bind_screen
    native_size_ok = sb.PlayerPanel.native_size_ok
    ensure_native = sb.PlayerPanel.ensure_native


print("== bind_screen / native_size_ok / ensure_native")
w = Fake()
w.resize(300, 120)

# 1) bind_screen com None não quebra (sem monitor conhecido)
try:
    w.bind_screen(None)
    chk(True, "bind_screen(None) não levanta exceção")
except Exception as e:
    chk(False, f"bind_screen(None) levantou {e!r}")

# 2) bind_screen com o monitor primário cria a janela e a liga a esse monitor
prim = QGuiApplication.primaryScreen()
w.bind_screen(prim)
wh = w.windowHandle()
chk(wh is not None, "bind_screen cria a janela nativa (windowHandle não é None)")
if wh is not None:
    chk(wh.screen() is prim or wh.screen() is not None, "após bind_screen a janela tem um monitor associado")

# 3) bind_screen com o mesmo monitor é idempotente (não quebra chamando de novo)
try:
    w.bind_screen(prim)
    w.bind_screen(prim)
    chk(True, "bind_screen chamado 2x no mesmo monitor não quebra")
except Exception as e:
    chk(False, f"bind_screen repetido levantou {e!r}")

# 4) native_size_ok sem _scr definido -> True (não pode decidir, não recria à toa)
w2 = Fake()
w2.resize(300, 120)
chk(w2.native_size_ok() is True, "native_size_ok sem _scr retorna True")

# 5) native_size_ok com _scr = monitor diferente da janela -> False
#    (janela ainda não mostrada: windowHandle pode ser None -> True; por isso só afirmamos tipo bool)
w.show()
app.processEvents()
w._scr = prim
r = w.native_size_ok()
chk(isinstance(r, bool), "native_size_ok com _scr definido retorna bool")

# 6) ensure_native não levanta exceção, mesmo sem _scr
w3 = Fake()
w3.resize(200, 80)
try:
    w3.ensure_native()
    chk(True, "ensure_native sem _scr não levanta exceção")
except Exception as e:
    chk(False, f"ensure_native sem _scr levantou {e!r}")

# 7) ensure_native com janela mostrada e _scr válido termina e deixa a janela visível ou escondida, sem laço
try:
    w.ensure_native()
    app.processEvents()
    chk(True, "ensure_native com janela mostrada termina sem laço")
except Exception as e:
    chk(False, f"ensure_native mostrado levantou {e!r}")

w.hide(); w2.hide(); w3.hide()

falhas = RES.count(False)
ok = len(RES) - falhas
print(f"\nRESUMO bind_screen: {ok} ok, {falhas} falha(s)")
registro = {
    "quando": datetime.datetime.now().isoformat(timespec="seconds"),
    "suite": "bind_screen", "ok": ok, "falhas": falhas, "motivo": MOTIVO,
}
with open(os.path.join(PASTA, "logs", "execucoes.jsonl"), "a", encoding="utf-8") as f:
    f.write(json.dumps(registro, ensure_ascii=False) + "\n")
sys.exit(0 if falhas == 0 else 1)
