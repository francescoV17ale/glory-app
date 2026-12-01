"""Programma Glory Archivio (PC e «Archivio squadra» sul telefono)."""


def test_programma_pc_si_apre(pc):
    pg = pc.apri("archivio/")
    testo = pg.inner_text("body")
    assert "Glory Archivio" in testo
    assert "lavori" in testo
    pc.foto("pc-archivio")
    pc.nessun_errore()


def test_archivio_squadra_sul_telefono(telefono):
    pg = telefono.apri("archivio/?app=1")
    assert "Glory Archivio" in pg.inner_text("body")
    telefono.foto("telefono-archivio-squadra")
    telefono.nessun_errore()


def test_programma_pc_apre_un_lavoro_nuovo_in_modifica(pc):
    """Il programma usa l'app dentro una finestra (?edit=1): deve caricarsi e restare pronta."""
    pg = pc.apri("index.html?edit=1")
    pg.wait_for_function("window.edReady===1", timeout=5000)
    assert pg.evaluate("typeof window.edOpen") == "function"
    pc.nessun_errore()
