"""Dati finti per i test: nessun cliente vero."""
import json
import urllib.parse

CONTRATTO_CI10X = {
    "cv": "CV-9999", "desc": "Prova", "cl": "C-10234 - BAR DI PROVA SRL", "se": "Sede di prova",
    "ind": "Via Roma 1 - Parma", "tel": "0521000000",
    "r": [
        {"q": 1, "d": "CI-10XB - CASSA AUTOMATICA CI-10X BANCONOTE"},
        {"q": 1, "d": "CI-10XC - CASSA AUTOMATICA CI-10X MONETE"},
        {"q": 1, "d": "MONITOR - MONITOR TOUCH 10"},
        {"q": 1, "d": "SNG_SUITE - SNG SUITE BACK OFFICE"},
        {"q": 1, "d": "INST - INSTALLAZIONE"},
    ],
    "rf": {"n": "Mario Rossi", "q": "Titolare", "t": "", "c": "3330000000", "e": "mario@example.com"},
    "nt": "", "tn": "", "st": "", "mer": "", "ins": "",
}

CONTRATTO_SENZA_BACKOFFICE = {
    "cv": "CV-8888", "desc": "", "cl": "C-20000 - FARMACIA FINTA", "se": "", "ind": "", "tel": "",
    "r": [
        {"q": 1, "d": "CI-5B - CASSA AUTOMATICA CI-5 BANCONOTE"},
        {"q": 1, "d": "CI-5C - CASSA AUTOMATICA CI-5 MONETE"},
        {"q": 1, "d": "INST - INSTALLAZIONE"},
    ],
    "rf": {"n": "", "q": "", "t": "", "c": "", "e": ""},
    "nt": "", "tn": "", "st": "", "mer": "", "ins": "",
}


def link_crm(contratto):
    """Indirizzo con cui l'estensione Glory CRM apre l'app."""
    return "?ext=1#crm=" + urllib.parse.quote(json.dumps(contratto))
