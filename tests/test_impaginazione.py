"""Impaginazione: niente pagine più larghe dello schermo, su telefono e PC.

Le foto delle pagine finiscono in test-results/ (su GitHub: allegato «schermate» del controllo).
"""
import pytest

from dati import CONTRATTO_CI10X, link_crm

LARGHEZZE = {"telefono-piccolo": (360, 740), "telefono": (390, 844), "tablet": (820, 1180), "pc": (1366, 800)}


def _larghezza_ok(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


@pytest.mark.parametrize("nome,dim", LARGHEZZE.items())
def test_app_non_esce_dallo_schermo(browser, base_url, nome, dim):
    from conftest import Pagina, _context
    ctx = _context(browser, *dim)
    p = Pagina(ctx.new_page(), base_url)
    for percorso, etichetta in [("", "home"), (link_crm(CONTRATTO_CI10X), "installazione")]:
        pg = p.apri(percorso)
        assert _larghezza_ok(pg), "La pagina %s esce dallo schermo a %d px" % (etichetta, dim[0])
        p.foto("larghezza-%s-%s" % (nome, etichetta))
    p.nessun_errore()
    ctx.close()


@pytest.mark.parametrize("nome,dim", LARGHEZZE.items())
def test_programma_pc_non_esce_dallo_schermo(browser, base_url, nome, dim):
    from conftest import Pagina, _context
    ctx = _context(browser, *dim)
    p = Pagina(ctx.new_page(), base_url)
    pg = p.apri("archivio/")
    assert _larghezza_ok(pg), "Il programma archivio esce dallo schermo a %d px" % dim[0]
    p.foto("larghezza-%s-archivio" % nome)
    p.nessun_errore()
    ctx.close()
