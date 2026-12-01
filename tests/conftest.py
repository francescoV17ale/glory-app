"""Impostazioni comuni dei test di Glory 2.0.

Avvia un piccolo server locale sulla cartella del repository, apre Chrome senza finestra
e prepara le pagine con l'accesso già fatto (nessuna password vera, nessun dato vero).
"""
import functools
import http.server
import os
import pathlib
import socketserver
import threading

import pytest
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "test-results"
PWH = None  # letto da index.html, così il test non dipende dalla password


def _pwh():
    global PWH
    if PWH is None:
        import re
        m = re.search(r'var PWH="([0-9a-f]{64})"', (ROOT / "index.html").read_text(encoding="utf-8"))
        PWH = m.group(1) if m else ""
    return PWH


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@pytest.fixture(scope="session")
def base_url():
    handler = functools.partial(_Quiet, directory=str(ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d/" % srv.server_address[1]
    srv.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        opts = {"headless": True}
        if os.environ.get("CHROME_PATH"):
            opts["executable_path"] = os.environ["CHROME_PATH"]
        b = p.chromium.launch(**opts)
        yield b
        b.close()


def _context(browser, width, height, tecnico="Tecnico Prova"):
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block",
                              locale="it-IT", timezone_id="Europe/Rome")
    init = 'try{localStorage.setItem("gla_ok","%s");' % _pwh()
    if tecnico:
        init += 'if(!localStorage.getItem("gla_tec"))localStorage.setItem("gla_tec","%s");' % tecnico
    init += "}catch(e){}"
    ctx.add_init_script(init)
    # nessuna chiamata verso internet: Google, Outlook ecc. non vengono mai contattati
    ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith("http://127.0.0.1")
              or route.request.url.startswith("data:") or route.request.url.startswith("blob:") else route.abort())
    return ctx


class Pagina:
    """Una scheda del browser che raccoglie gli errori della console."""

    def __init__(self, page, base_url):
        self.page = page
        self.base = base_url
        self.errori = []
        page.on("pageerror", lambda e: self.errori.append("Errore JavaScript: %s" % e))
        page.on("console", lambda m: self.errori.append("Console: %s" % m.text)
                if m.type == "error" and "net::ERR_FAILED" not in m.text else None)

    def apri(self, percorso=""):
        self.page.goto(self.base + percorso)
        self.page.wait_for_load_state("networkidle")
        return self.page

    def foto(self, nome):
        SHOTS.mkdir(exist_ok=True)
        self.page.screenshot(path=str(SHOTS / (nome + ".png")), full_page=True)

    def nessun_errore(self):
        assert not self.errori, "\n".join(self.errori)


@pytest.fixture
def telefono(browser, base_url):
    ctx = _context(browser, 390, 844)
    p = Pagina(ctx.new_page(), base_url)
    yield p
    ctx.close()


@pytest.fixture
def pc(browser, base_url):
    ctx = _context(browser, 1366, 800)
    p = Pagina(ctx.new_page(), base_url)
    yield p
    ctx.close()
