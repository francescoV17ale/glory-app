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


def test_dotazione_e_avviso_voci_importanti(telefono):
    """Dotazione in cima alla scheda (promemoria); in pulizia le voci ★ avvisano al passo successivo."""
    pg = telefono.apri("#inst")
    assert "Dotazione · 0 di" in pg.inner_text("#app")
    pg = telefono.apri("#loc")
    pg.evaluate("S.sc='Pulizia e revisione';save();lsSet('gla_vista','passi');render()")
    assert "importanti mancanti" in pg.inner_text("#app")
    pg.get_by_role("button", name="Avanti").first.click()
    assert "Non hai spuntato" in pg.inner_text(".ovl")
    pg.get_by_role("button", name="Prosegui lo stesso").click()
    assert pg.evaluate("curStep()") == 1
    pg.evaluate("lsSet('gla_vista','unica')")
    telefono.nessun_errore()


def test_installa_da_preparazione(telefono):
    """Tasto «Installa» su una Preparazione completa: nuova Installazione con CV, modello, codice impianto e adesivi."""
    pg = telefono.apri("#prep")
    pg.evaluate("S={tec:'Prova',m:'CI-10X',pt:'Completa',cvc:'CV-1234',mtD:'IMP1',adx:1,mtx:1};save();render()")
    pg.get_by_role("button", name="🔧 Installa questa macchina").click()
    if pg.locator(".ovl").count():
        pg.get_by_role("button", name="Sostituisci").click()
    pg.wait_for_timeout(500)
    s = _scheda_inst(pg)
    assert s.get("cv") == "CV-1234" and s.get("m1") == "CI-10X" and s.get("mt1") == "IMP1" and s.get("adx") == 1
    assert "Da Preparazione" in pg.inner_text("#app")
    telefono.nessun_errore()


def test_mail_cliente_dal_crm_chiede_conferma(telefono):
    """Email del cliente dal CRM: serve la conferma del cliente; scritta a mano no. Non va nel PDF."""
    pg = telefono.apri("#inst")
    pg.evaluate("S={cl:'Prova',n:1,m1:'CI-10X',eml:'info@prova.it',emlCrm:1};PH.inst=[{n:'DDT.jpg',w:1,h:1,th:'data:image/jpeg;base64,AA==',tn:'',b:''}];save();render();1")
    ids = pg.evaluate("V.inst.blocks(S).map(function(x){return x.id||x.t})")
    assert ids.index("eml") > ids.index("f4") and "emlok" in ids and "ddts" in ids
    pg.get_by_role("button", name="📤 Invia DDT al cliente").click()
    assert "falla confermare" in pg.inner_text("#app")
    assert "info@prova.it" not in pg.evaluate("JSON.stringify(pdfRows(V.inst.blocks(S)))")
    telefono.nessun_errore()


def test_ddt_cartaceo_nel_pdf(telefono):
    """Spunta facoltativa: se spuntata compare nel PDF, altrimenti no; non conta nell'avanzamento."""
    pg = telefono.apri("#inst")
    assert "DDT cartaceo" in pg.inner_text("#app")
    assert "DDT cartaceo" not in pg.evaluate("JSON.stringify(pdfRows(V.inst.blocks(S)))")
    pg.get_by_role("button", name="DDT cartaceo").click()
    assert pg.evaluate("S.ddtc") == 1
    assert "DDT cartaceo firmato e consegnato al cliente" in pg.evaluate("JSON.stringify(pdfRows(V.inst.blocks(S)))")
    telefono.nessun_errore()


def test_installazione_mail_magazzino_richiesta_ddt(telefono):
    """Installazione: la Mail al magazzino è in alto e chiede il DDT; in fondo non c'è più."""
    pg = telefono.apri("#inst")
    assert pg.locator("button.magb").count() == 1
    u = pg.evaluate("S={cv:'CV-5216',cl:'A-1 - BAR',se:'Roma',n:1,m1:'CI-10X',a1:'123',c1:'456'};save();render();magMail(S)")
    import urllib.parse as up
    u = up.unquote(u)
    assert "Richiesta DDT · Installazione · CV-5216" in u and "preparare il DDT" in u and "RBW" in u
    assert pg.get_by_role("button", name="Mail al magazzino", exact=True).count() == 0
    telefono.nessun_errore()


def test_dotazione_chiesta_dopo_scelta_tipo_e_passo_arancione(telefono):
    """In loco a passi: il tipo si sceglie al passo 2, il controllo dotazione scatta lo stesso; passo 1 non verde con ★ mancanti."""
    pg = telefono.apri("#loc")
    pg.evaluate("localStorage.setItem('gla_vista','passi');1")
    pg.reload()
    pg.wait_for_function("typeof view==='string'&&!!view&&!!V[view]")
    pg.evaluate("S={tec:'F',dt:'2026-12-01',rf:'1',cl:'Bar',se:'Roma',sc:'Pulizia e revisione',md:'CI-5'};save();siSet(view,1);render();1")
    pg.evaluate("goStep(2);1")
    assert "Dotazione mancante" in pg.inner_text(".ovl")
    pg.get_by_role("button", name="Torna alla dotazione").click()
    assert pg.evaluate("curStep()") == 0
    assert "done" not in pg.locator("button.dot").first.get_attribute("class")
    telefono.nessun_errore()


def test_passo_corrente_resta_se_cambiano_i_passi(telefono):
    """Se si aggiunge un passo prima (SNG Cloud), la scheda resta sullo stesso passo."""
    pg = telefono.apri("#inst")
    pg.evaluate("localStorage.setItem('gla_vista','passi');1")
    pg.reload()
    pg.wait_for_function("typeof view==='string'&&!!view&&!!V[view]")
    pg.evaluate("S={tec:'F',n:1,m1:'CI-10X'};save();render();var k=ST.map(function(s){return s.x}).indexOf('Consegna');siSet(view,k);render();S.bo='Sì';save();render();1")
    assert pg.evaluate("ST[curStep()].x") == "Consegna"
    telefono.nessun_errore()


def test_preparazione_ddt_e_installazione_dal_cv(telefono):
    """Preparazione: DDT con più macchine → si sceglie quale; Installazione con lo stesso CV propone le matricole della Preparazione."""
    pg = telefono.apri("#prep")
    assert pg.get_by_text("Hai il DDT? Caricalo e precompilo").count() == 1
    R = '{"ser":[{"t":"B","md":"CI-10X","n":"1001"},{"t":"B","md":"CI-10X","n":"1002"},{"t":"C","md":"CI-10X","n":"2001"},{"t":"C","md":"CI-10X","n":"2002"}]}'
    pg.evaluate("RD={open:1,found:%s};readerDlg();1" % R)
    pg.get_by_role("dialog").get_by_role("button", name="1002").click()
    pg.get_by_role("dialog").get_by_role("button", name="2002").click()
    pg.get_by_role("button", name="Compila").click()
    assert pg.evaluate("S.mtB+'/'+S.mtM") == "1002/2002"
    pg.evaluate("S.cvc='CV-5216';S.pt='Completa';S.mtD='IMP9';save();1")
    pg.evaluate("new Promise(function(ok){arcPut({id:Date.now(),v:'prep',d:Date.now(),n:'p',s:JSON.parse(JSON.stringify(S)),ph:[],st:'fatto'},ok,ok)})")
    pg.evaluate("location.hash='#inst';1")
    pg.wait_for_timeout(300)
    pg.evaluate("S={cv:'CV-5216',n:1,m1:'CI-10X'};save();render();1")
    pg.get_by_role("button", name="Prendi matricole e codice impianto").click()
    assert pg.evaluate("S.a1+'/'+S.c1+'/'+S.mt1") == "1002/2002/IMP9"
    telefono.nessun_errore()


def test_promemoria_lavori_da_inviare_alla_riapertura(telefono):
    """Riaprendo l'app con lavori archiviati non inviati compare il promemoria in home; «Dopo» lo chiude."""
    pg = telefono.apri("")
    pg.evaluate("new Promise(function(ok){arcPut({id:Date.now(),v:'loc',d:Date.now(),n:'Prova',s:{tec:'F'},ph:[],st:'fatto'},ok,ok)})")
    pg.reload()
    pg.wait_for_load_state("networkidle")
    pg.wait_for_timeout(500)
    assert "1 lavoro da inviare al PC" in pg.inner_text("#app")
    pg.get_by_role("button", name="Dopo").click()
    assert "da inviare al PC" not in pg.locator(".pcb").all_inner_texts().__str__()
    telefono.nessun_errore()


def test_in_loco_livello_contratto(telefono):
    """In loco: il livello del contratto sostituisce la spunta «Contratto full»; va nel PDF, non nelle note; Full = tutti gli aggiornamenti."""
    pg = telefono.apri("#loc")
    pg.evaluate("S={tec:'F',cl:'Bar',sc:'Modulo monete',md:'CI-10X'};save();render();1")
    assert pg.evaluate("locUpd(S).B") is False
    pg.evaluate("S.liv='Full Plus';save();render();1")
    assert pg.evaluate("locUpd(S).B") is True
    assert "Full Plus" in pg.evaluate("JSON.stringify(pdfRows(V.loc.blocks(S)))")
    assert "Full Plus" not in pg.evaluate("noteText()")
    pg.evaluate("S={tec:'F',cl:'Bar',sc:'Modulo monete',md:'CI-10X',fl:1};save();render();1")
    assert pg.evaluate("S.liv") == "Full 1"
    telefono.nessun_errore()


CERR_FINTO = {"v": 2, "P": ["Banconota incastrata", "Togli la banconota", "Sensore sporco", "Pulisci il sensore", "CPU guasta", "Sostituisci la CPU"],
              "m": {"CI-10XB": {"u": "RBW-200", "pk": {"T": ["Trasporto/sensore", "corpo estraneo, sensore sporco"]}, "df": "Reset",
                                "proc": [[[["11", "11"]], "Reset in corso"]],
                                "r": [["0103", [["0103", "0103"]], "Mancata alimentazione dal feed", "[T]"], ["023x", [["023x", "023x"]], "Sensore oscurato", "[T], RAS 1031-1033"]],
                                "man": {"0103": {"c": [[0, 1, []], [2, 3, ["6400"]]], "g": [[4, 5, []]], "r": "Reset"}},
                                "rn": [["6400", "6400", "Lettura uscita sensori"]]},
                    "CI-10XM": {"u": "RCW-200", "pk": {}, "df": "Reset", "proc": [], "r": [["0101", [["0101", "0101"]], "Motore feed", ""]], "man": {}, "rn": []}}}


def test_cerror_suggerimenti_sotto_codice_errore(telefono):
    """C-Error: dati da Drive (qui finti); sotto il codice errore significato, fase, cosa fare in ordine, RAS; nel rapportino codice + significato."""
    import json
    pg = telefono.apri("#loc")
    pg.evaluate("lsSet('gla_cerr',%s);CERR=null;1" % json.dumps(json.dumps(CERR_FINTO)))
    pg.evaluate("S={tec:'F',cl:'Bar',sc:'Modulo banconote',md:'CI-10X'};save();render();1")
    inp = pg.locator("input[aria-label='Codice errore']").first
    inp.fill("0103-110")
    box = pg.locator(".cerr").first
    assert "Mancata alimentazione dal feed" in box.inner_text()
    assert "reset in corso" in box.inner_text()
    box.locator(".cbt").click()
    t = pg.locator(".cerr").first.inner_text()
    assert "Banconota incastrata" in t and "se non basta" in t.lower() and "RAS 6400 · Lettura uscita sensori" in t
    inp.fill("0101")
    assert "esiste nel modulo monete" in pg.locator(".cerr").first.inner_text()
    pg.evaluate("S.r1_er='0103';save();1")
    assert "Codice errore: 0103 · Mancata alimentazione dal feed." in pg.evaluate("noteText()")
    telefono.nessun_errore()


def test_cerror_preparazione_problema_collaudo(telefono):
    """Preparazione: «Problema durante il collaudo: Sì» → modulo + codice errore con i suggerimenti."""
    import json
    pg = telefono.apri("#prep")
    pg.evaluate("lsSet('gla_cerr',%s);CERR=null;1" % json.dumps(json.dumps(CERR_FINTO)))
    pg.evaluate("S={tec:'F',m:'CI-10X',pt:'Completa',pcp:'Sì',pcm:'Banconote'};save();render();1")
    pg.locator("input[aria-label='Codice errore']").first.fill("0103")
    assert "Mancata alimentazione dal feed" in pg.locator(".cerr").first.inner_text()
    pg.evaluate("S.pc_er='0103';save();1")
    assert "0103 · Mancata alimentazione dal feed" in pg.evaluate("JSON.stringify(pdfRows(V.prep.blocks(S)))")
    telefono.nessun_errore()
