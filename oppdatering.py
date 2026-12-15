import os
import re
import requests
from bs4 import BeautifulSoup
import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime

# Initialiser Firebase
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)

db = firestore.client()

MANEDER = {
    'januar': 1, 'februar': 2, 'mars': 3, 'april': 4,
    'mai': 5, 'juni': 6, 'juli': 7, 'august': 8,
    'september': 9, 'oktober': 10, 'november': 11, 'desember': 12
}

def finn_tidligste_dato(tekst):
    # Finn alle forekomster av 'tall. måned'
    treff_liste = re.findall(r'(\d{1,2})\.\s+([a-zA-ZæøåÆØÅ]+)', tekst)
    gyldige_datoer = []

    for dag_str, maaned_str in treff_liste:
        maaned_navn = maaned_str.lower()
        if maaned_navn in MANEDER:
            maaned_nr = MANEDER[maaned_navn]
            dag_nr = int(dag_str)
            # Antar årstall 2027 basert på kontekst
            dato_obj = datetime(2027, maaned_nr, dag_nr)
            gyldige_datoer.append((dato_obj, f"{dag_str}. {maaned_str}"))

    if gyldige_datoer:
        # Sorter kronologisk og returner den tidligste
        gyldige_datoer.sort(key=lambda x: x[0])
        tidligste = gyldige_datoer[0][1]
        print(f"DEBUG: Alle funnede datoer: {[d[1] for d in gyldige_datoer]}")
        print(f"DEBUG: Valgte tidligste dato: {tidligste}")
        return tidligste

    print(f"DEBUG: Ingen gyldige datoer funnet.")
    return None

def skrap_og_oppdater():
    kilder = [
        {
            "navn": "Vestnorsk Filmsenter",
            "url": "https://vestnorskfilm.no/hva-skjer/frist-vestnorsk-filmsenter"
        },
    ]

    for kilde in kilder:
        try:
            print(f"Skraper {kilde['navn']}...")
            response = requests.get(kilde['url'])
            soup = BeautifulSoup(response.text, 'html.parser')
            
            elementer = soup.find_all(['p', 'h1', 'h2', 'h3', 'li'])
            full_tekst = " ".join([el.get_text(separator=' ') for el in elementer])
            
            print(f"DEBUG: Utdratt tekstlengde for {kilde['navn']}: {len(full_tekst)} tegn")
            
            funnet_frist = finn_tidligste_dato(full_tekst)
            
            if funnet_frist:
                print(f"Fant tidligste frist for {kilde['navn']}: {funnet_frist}")
                doc_ref = db.collection(u'users').document(u'default_user').collection(u'orders').document(kilde['navn'])
                doc_ref.set({
                    'title': f"Søknadsfrist - {kilde['navn']}",
                    'status': 'Planlagt',
                    'deadline_text': funnet_frist
                }, merge=True)
            else:
                print(f"⚠️ Kunne ikke finne spesifikk dato for {kilde['navn']}")

        except Exception as e:
            print(f"Feil ved skraping av {kilde['navn']}: {e}")

    with open("oppdatering_logg.txt", "w") as f:
        f.write("Oppdatering fullført.")

if __name__ == '__main__':
    skrap_og_oppdater()
