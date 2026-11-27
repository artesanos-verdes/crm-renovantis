#!/usr/bin/env python3
"""Ajoute les lots manquants directement dans Firestore (crm/state).
Équivalent Python de push_lots.js, pour un Mac sans Node (python3 est fourni avec macOS).
Le mot de passe n'est JAMAIS écrit dans ce fichier : il est demandé au lancement.

Usage (dans TON Terminal) :
  cd ~/crm-renovantis && python3 push_lots.py
  ou, avec un accès admin gcloud :
  FB_TOKEN="$(gcloud auth print-access-token)" python3 push_lots.py

Anti-doublon : un lot déjà présent (même réf GreenFlex) est ignoré.
"""
import getpass
import json
import os
import random
import string
import sys
import time
import urllib.error
import urllib.request

API_KEY = "AIzaSyBIoyI1GHVePcvloM0O6m2aLYsZrhxDJrE"
PROJECT = "artesanos-verdes-renovantis"
EMAIL = os.environ.get("FB_EMAIL", "jonathan@artesanosverdes.com")
TOKEN = os.environ.get("FB_TOKEN")  # access token OAuth (gcloud) — accès admin, pas de mot de passe


def lot_id():
    return "l" + "".join(random.choices(string.ascii_lowercase + string.digits, k=7))


def A(rows):
    # [nom, kWh, m²] ou [nom, kWh, m², {champs propres au dossier : pago, mat…}]
    return [{"p": r[0], "kwh": r[1], "m2": r[2], **(r[3] if len(r) > 3 else {})} for r in rows]


# --- Lots à insérer (ignorés s'ils existent déjà) ---
# Dossiers « Comercial Renovantis » seulement : FHE et Sacha sont exclus.
LOTS = [
    {
        "ref": "CA20260414 · G11", "vague": "Galicia 11", "ccaa": "Galicia", "date": "2026-06",
        "statut": "À facturer", "part": "GreenFlex", "mode": "detail",
        "prixKwh": 0.145, "pagoCEE": 165.60, "coutM2": 10, "splitAV": 0.5, "chargeLabel": "Pago CEE (€/dossier)",
        "actuaciones": A([
            ["Purificacion Fernandez Nuñez", 34727, 177],
            ["Angelita Alvarez Vaquero (RES010)", 55880, 322],  # surface isolée déclarée (CRM Artesanos Verdes)
            ["MARIA DEL CARMEN FERNANDEZ YAÑEZ (LG CARREETERA 37)", 9705, 61],
            ["DOMINGO SALGADO CARRACEDO (DA PENA 24)", 22162, 108],
            ["Domingo Pousada Nuñez", 33415, 204], ["Maria del Rosario Nieves Martinez", 17925, 125],
        ]),
    },
    {
        "ref": "CA20260308 · CL14", "vague": "CL 14", "ccaa": "Castilla y León", "date": "2026-05",
        "statut": "À facturer", "part": "GreenFlex", "mode": "detail",
        "prixKwh": 0.145, "pagoCEE": 174.30, "coutM2": 10, "splitAV": 0.5, "chargeLabel": "Pago CEE (€/dossier)",
        "actuaciones": A([
            ["Luis Angel del Teso Moya/ Rosaura Gallego", 13740, 88], ["Dacio Boyano Romero", 21678, 93],
            ["Maria Isabel Vasalo Sanchez", 22222, 110], ["Ignacio Dieguez Barja-RENOVANTIS", 16928, 75],
            ["Micaela Pelaez Romero-RENOVANTIS", 13256, 53], ["Encarnacion Lorenzo Baz-RENOVANTIS", 14219, 63],
            ["Judit Sabanes Ramirez (Juan Antonio Ferrero Matellanes)", 20519, 117], ["Luisa Boyano Gallego", 24500, 124],
            ["Antonio Benito Caballero (Natividad Fernandez Pelaez)", 22010, 97.55], ["Manuel Cabo Bernardo", 12938, 62],
            ["Piedad Gallego Romero (Mercedes Romero Romero)", 9904, 56],
        ]),
    },
    {
        "ref": "CA20260434 · Madrid 3", "vague": "Madrid 3", "ccaa": "Madrid", "date": "2026-06",
        "statut": "À facturer", "part": "GreenFlex", "mode": "detail",
        "prixKwh": 0.145, "pagoCEE": 145.20, "coutM2": 10, "splitAV": 0.5, "chargeLabel": "Pago CEE (€/dossier)",
        "actuaciones": A([
            ["Comunidad de propietarios C.P. C/ ZARZUELA, 5 (KARIMA)", 50273, 311, {"pago": 225.20}],
            ["Pedro Gonzalez Mohino Solís Es1 Pl00 PtA", 4234, 26], ["Pedro Gonzalez Mohino Solís Es1 Pl00 PtB", 4234, 26],
            ["Maria Rosario Salvachua", 46814, 293],
        ]),
    },
    {
        "ref": "CA20260156 · CL12", "vague": "CL 12", "ccaa": "Castilla y León", "date": "2026-03",
        "statut": "À facturer", "part": "GreenFlex", "mode": "detail",
        "prixKwh": 0.140, "pagoCEE": 174.30, "coutM2": 10, "splitAV": 0.5, "chargeLabel": "Pago CEE (€/dossier)",
        "actuaciones": A([
            ["Rufino Pelaez Rodriguez", 12738, 57], ["Jorge Rocha Vazquez", 14909, 84.3],
            ["Ana María Joaquín Román", 26903, 122], ["María Esther Brito Baz", 19560, 112],
            ["Antonia Alonso Lorenzo", 23473, 104], ["Maria Rosario Dieguez Lorenzo", 23306, 82.23],
            ["María Isabel Tomás Tomás", 16872, 60], ["Vicente Guerra Rodríguez", 16984, 76],
            ["Argelina Pelaez Pelaez", 12602, 65], ["Olegario Peláez Peláez", 23244, 101],
            ["María de los Angeles Lagarejos Fernandez", 20280, 87], ["Trinidad Carracedo Bruña", 19385, 111],
        ]),
    },
    {
        "ref": "CA20260159 · CL2025 (2)", "vague": "CL 2025", "ccaa": "Castilla y León", "date": "2026-03",
        "statut": "À facturer", "part": "GreenFlex", "mode": "detail",
        "prixKwh": 0.140, "pagoCEE": 180.41, "coutM2": 10, "splitAV": 0.5, "chargeLabel": "Pago CEE (€/dossier)",
        "actuaciones": A([
            ["José Alfredo Pastrana Pastrana", 7169, 65.46, {"perito": "Termogenia", "pago": 180.41}],
            ["Rafael Pedro García Díaz", 15228, 115.61, {"perito": "Termogenia", "pago": 180.41}],
            ["Angel Pérez Rojo", 16102, 85, {"perito": "Termogenia", "pago": 180.41}],
            ["Jesús Del Riego Muñoz", 21765, 86, {"perito": "Termogenia", "pago": 180.41}],
            ["Jose Antonio Aller Cuesta", 5273, 25, {"perito": "Termogenia", "pago": 180.41}],
            ["Julio Justo Blanco", 25387, 113.6, {"perito": "Icerti", "pago": 174.30}],
        ]),
    },
    {
        "ref": "CA20260421 · CL16", "vague": "CL 16", "ccaa": "Castilla y León", "date": "2026-06",
        "statut": "À facturer", "part": "GreenFlex", "mode": "detail",
        "prixKwh": 0.145, "pagoCEE": 174.30, "coutM2": 10, "splitAV": 0.5, "chargeLabel": "Pago CEE (€/dossier)",
        "actuaciones": A([["Teolindo Escuredo Remesal", 12749, 73], ["Jose Luis Cuesta", 40189, 280.26]]),
    },
    {
        "ref": "CA20260370 · G10", "vague": "Galicia 10", "ccaa": "Galicia", "date": "2026-06",
        "statut": "À facturer", "part": "GreenFlex", "mode": "detail",
        "prixKwh": 0.145, "pagoCEE": 165.60, "coutM2": 10, "splitAV": 0.5, "chargeLabel": "Pago CEE (€/dossier)",
        "actuaciones": A([
            ["Ceferino Laranjo Duarte (Purificacion)", 7951, 79],
            ["Benigno Fidalgo Rodriguez (Ubalda Vidueira García)", 12580, 71.43],
            ["Antonio Dos Santos De Silva", 12763, 89],
            ["MARIA DEL CARMEN FERNANDEZ YAÑEZ (LG CARREETERA 38)", 12906, 80],
            ["MARCOS PEREZ FERREIRA (RES010)", 16116, 67.03],  # 27,38 + 39,65 m²
            ["Marcos Perez Ferreira (RES010)", 18656, 79.24],  # 39 + 40,24 m²
            ["Francisco Javier Gañan Rincon", 19455, 110],
        ]),
    },
    {
        # Lot Ness (hors GreenFlex) : Ness a payé Renovantis à 0,125 €/kWh, Renovantis a payé Icerti ;
        # encaisseRN = HT encaissé (I-26-09-2 + I-26-11-1) → Renovantis doit à Artesanos matériaux + 50 % de la marge
        "ref": "P00782 · Galicia NESS", "vague": "Galicia NESS", "ccaa": "Galicia", "date": "2026-11",
        "statut": "À facturer", "part": "NESS", "mode": "detail",
        "encaisseRN": 33101.64, "encaisseNote": "I-26-09-2 (30 %) + I-26-11-1 (70 %)",
        "prixKwh": 0.125, "pagoCEE": 165.60, "coutM2": 10, "splitAV": 0.5, "chargeLabel": "Pago CEE (€/dossier)",
        "actuaciones": A([
            ["Maria Aurora Yañez Dominguez", 17855, 94], ["María Estrella Rodríguez Guerra", 31372, 139],
            ["Concepción Rodriguez Garcia", 15675, 119], ["Pablo Dieguez Ortega", 11795, 77],
            ["Maria Teresa Barreira Ferreira/Francisco Gonzalez", 17622, 126], ["Pilar Rodriguez Vidueira", 21978, 132],
            ["Jesus Luis Barrera (m² estimé)", 12354, 68.18],  # surfaces absentes de la fiche : kWh / 181,2
            ["Genoveva Martinez Fraiz", 18214, 108],  # 55 + 53 m²
            ["Indalecio Garcia Martinez/Pilar", 13471, 82], ["Luis Villarino Alvarez (m² estimé)", 14141, 78.04],
            ["Leopoldo Barja Barreira", 18235, 111], ["Encarnacion Ferreira Dieguez", 13173, 86],
            ["Ceferino Laranjo Duarte", 19129, 110], ["Maximina Blanco Dieguez/FLORINDA (m² estimé)", 16928, 93.42],
            ["Antonio Quintairos Folgoso (m² estimé)", 24141, 133.23],
        ]),
    },
]

DOC = f"https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents/crm/state"


def norm(s):
    return "".join(str(s or "").lower().split())


def call(url, method="GET", headers=None, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    h = dict(headers or {})
    if data is not None:
        h["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=h)) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:  # Firestore / Identity Toolkit renvoient {"error": {...}}
        try:
            return json.load(e)
        except ValueError:
            return {"error": {"message": f"HTTP {e.code}"}}


def fail(msg):
    print("❌", msg)
    sys.exit(1)


def main():
    # 1) Authentification
    if TOKEN:
        H = {"Authorization": "Bearer " + TOKEN, "x-goog-user-project": PROJECT}
        print("✓ Auth par token OAuth (accès admin owner)")
    else:
        pwd = os.environ.get("FB_PASS") or getpass.getpass(f"Mot de passe du CRM pour {EMAIL} : ")
        auth = call(f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={API_KEY}",
                    "POST", body={"email": EMAIL, "password": pwd, "returnSecureToken": True})
        if not auth.get("idToken"):
            fail("Connexion échouée : " + auth.get("error", {}).get("message", "?"))
        H = {"Authorization": "Bearer " + auth["idToken"]}
        print("✓ Connecté :", EMAIL)

    # 2) Lecture de l'état courant
    doc = call(DOC, headers=H)
    if "error" in doc:
        fail("Lecture Firestore : " + doc["error"].get("message", "?"))
    payload = doc.get("fields", {}).get("payload", {}).get("stringValue")
    if not payload:
        fail("Champ payload introuvable")
    state = json.loads(payload)
    print("✓ État lu :", len(state["lots"]), "lots en ligne")

    # 3) Ajout des lots manquants (anti-doublon sur la réf GreenFlex)
    added = 0
    for lot in LOTS:
        key = norm(lot["ref"].split(" · ")[0])
        if any(norm((l.get("ref") or "").split(" · ")[0]) == key for l in state["lots"]):
            print("  ⏭  déjà présent :", lot["ref"])
            continue
        state["lots"].append({"id": lot_id(), **lot})
        print("  ➕ ajouté :", lot["ref"])
        added += 1
    if not added:
        print("Rien à ajouter — tout est déjà en ligne.")
        return

    # 4) Réécriture
    url = DOC + "?updateMask.fieldPaths=payload&updateMask.fieldPaths=updatedAt&updateMask.fieldPaths=by"
    res = call(url, "PATCH", headers=H, body={"fields": {
        "payload": {"stringValue": json.dumps(state, ensure_ascii=False, separators=(",", ":"))},
        "updatedAt": {"integerValue": str(int(time.time() * 1000))},
        "by": {"stringValue": EMAIL + " (script)"},
    }})
    if "error" in res:
        fail("Écriture Firestore : " + res["error"].get("message", "?"))
    print(f"\n✅ {added} lot(s) ajouté(s). Total : {len(state['lots'])} lots. Sync immédiate sur tous les navigateurs connectés.")


if __name__ == "__main__":
    main()
