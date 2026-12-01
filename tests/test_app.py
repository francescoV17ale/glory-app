"""App Glory 2.0 (telefono): home, schede, contratto dal CRM, note, PDF, archivio."""
import json
import pathlib

import pytest

from dati import CONTRATTO_CI10X, CONTRATTO_SENZA_BACKOFFICE, link_crm

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEDE = {
    "inst": "Installazione",
    "prep": "Preparazione macchine",
    "rip": "Riparazioni in laboratorio",
    "loc": "Interventi in loco",
    "altro": "Altre attività",
    "rit": "Ritiro dispositivo",
}


def test_home_mostra_tutte_le_schede(telefono):
    pg = telefono.apri()
    testo = pg.inner_text("#app")
    for titolo in SCHEDE.values():
        assert titolo in testo, "Manca la scheda «%s» in home" % titolo
    telefono.foto("telefono-home")
    telefono.nessun_errore()


@pytest.mark.parametrize("vista,titolo", SCHEDE.items())
def test_ogni_scheda_si_apre(telefono, vista, titolo):
    pg = telefono.apri("#" + vista)
    assert pg.inner_text("#ttl") == titolo
    assert "completati" in pg.inner_text("#app")
    telefono.foto("telefono-scheda-" + vista)
    telefono.nessun_errore()


def _scheda_inst(pg):
    return json.loads(pg.evaluate("localStorage.getItem('gla_inst')") or "{}")


def test_contratto_crm_compila_installazione(telefono):
    pg = telefono.apri(link_crm(CONTRATTO_CI10X))
    testo = pg.inner_text("#app")
    assert "Contratto CV-9999 caricato dal CRM" in testo
    s = _scheda_inst(pg)
    assert s.get("cv") == "CV-9999"
    assert s.get("cl") == "C-10234 - BAR DI PROVA SRL"
    assert s.get("m1") == "CI-10X" and s.get("n") == 1, "Banconote + monete dello stesso CI-10X = un solo dispositivo"
    assert s.get("mon") == "Sì", "Il monitor nel contratto deve risultare presente"
    assert s.get("sng") == "Windows", "SNG Suite = back office Windows"
    assert "Cablaggio e alimentazione monitor" in testo
    assert "INST - INSTALLAZIONE" not in s.get("nte", ""), "Le righe di installazione non vanno nelle note tecniche"
    telefono.foto("telefono-installazione-da-crm")
    telefono.nessun_errore()


def test_contratto_senza_monitor_ne_backoffice(telefono):
    pg = telefono.apri(link_crm(CONTRATTO_SENZA_BACKOFFICE))
    s = _scheda_inst(pg)
    assert s.get("m1") == "CI-5"
    assert s.get("mon") != "Sì"
    assert not s.get("sng"), "Nessun back office nel contratto"
    assert "Cablaggio e alimentazione monitor" not in pg.inner_text("#app")
    telefono.nessun_errore()


def test_note_rapportino(telefono):
    pg = telefono.apri(link_crm(CONTRATTO_CI10X))
    note = pg.evaluate("noteText()")
    assert note.startswith("Installato dispositivo Glory CI-10X")
    assert "RBW200-" in note and "RCW200-" in note
    assert "Codice impianto" in note
    assert "ore" not in note.lower().split(), "Le ore di manodopera restano fuori dalle note"
    telefono.nessun_errore()


def test_pdf_si_genera(telefono):
    pg = telefono.apri(link_crm(CONTRATTO_CI10X))
    pdf = pg.evaluate("(function(){var r=pdfFile();return {fn:r.fn,b:Array.from(r.u)}})()")
    dati = bytes(pdf["b"])
    assert dati.startswith(b"%PDF"), "Il file non è un PDF"
    assert dati.rstrip().endswith(b"%%EOF")
    testo = dati.decode("latin-1")
    assert "CV-9999" in testo and "BAR DI PROVA SRL" in testo
    assert pdf["fn"].endswith(".pdf") and "BAR DI PROVA" in pdf["fn"]
    telefono.nessun_errore()


def test_mail_magazzino_senza_destinatari_fissi(telefono):
    pg = telefono.apri(link_crm(CONTRATTO_CI10X))
    mail = pg.evaluate("magMail(S)")
    assert mail.startswith("mailto:?"), "Il destinatario si scrive a mano: niente indirizzi fissi"
    assert "C-10234" in mail
    sorgente = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "@sidparma.it" not in sorgente, "Nessun indirizzo email aziendale nel codice pubblico"
    telefono.nessun_errore()


def test_archivia_e_ritrova_il_lavoro(telefono):
    pg = telefono.apri(link_crm(CONTRATTO_CI10X))
    pg.get_by_text("Archivia o metti in pausa").click()
    pg.get_by_role("button", name="Lavoro concluso").click()
    pg.wait_for_timeout(500)
    pg = telefono.apri("#arc")
    assert "Tutto (1)" in pg.inner_text("#app"), "Il lavoro archiviato non è nell'archivio"
    pg.reload()
    pg.wait_for_load_state("networkidle")
    assert "Tutto (1)" in pg.inner_text("#app"), "Dopo aver riaperto l'app il lavoro deve esserci ancora"
    # il filtro di partenza «Aperti» nasconde i lavori conclusi: lo togliamo
    pg.get_by_role("button", name="Azzera").click()
    assert "BAR DI PROVA SRL" in pg.inner_text("#app"), "Il lavoro concluso non compare togliendo i filtri"
    telefono.foto("telefono-archivio")
    telefono.nessun_errore()


def test_condividi_non_esiste_piu(telefono):
    pg = telefono.apri(link_crm(CONTRATTO_CI10X))
    pg.get_by_role("button", name="PDF e scheda ▾").click()
    assert "Condividi" not in pg.inner_text("#app")
    manifest = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert "share_target" not in manifest
    telefono.nessun_errore()


def test_versioni_allineate():
    """VER in index.html, version.json e cache del service worker devono avere lo stesso numero."""
    import re
    ver = int(re.search(r"var VER=(\d+)", (ROOT / "index.html").read_text(encoding="utf-8")).group(1))
    vj = json.loads((ROOT / "version.json").read_text(encoding="utf-8"))["ver"]
    sw = int(re.search(r'CACHE = "glory-v(\d+)"', (ROOT / "sw.js").read_text(encoding="utf-8")).group(1))
    assert ver == vj == sw, "Versioni diverse: index.html %s, version.json %s, sw.js %s" % (ver, vj, sw)
