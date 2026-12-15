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
    Gyldige_datoer = []

    for dag_str, maaned_str in treff_liste:
        maaned_navn = maaned_str.lower()
        if maaned_navn in MANEDER:
            Maaned_nr = MANEDER[maaned_navn]
            Dag_nr = int(dag_str)
            # Antar årstall 2027 basert på kontekst
            Dato_obj = datetime(2027, Maaned_nr, Dag_nr)
            Gyldige_datoer.append((Dato_obj, f"{dag_str}. {maaned_str}"))

    if gyldige_datoer:
        # Sorter kronologisk og returner den tidligste
        Gyldige_datoer.sort(key=lambda x: x[0])
        Tidligste = gyldige_datoer[0][1]
        Print(f"DEBUG: Alle funnede datoer: {[d[1] for d in gyldige_datoer]}")
        Print(f"DEBUG: Valgte tidligste dato: {tidligste}")
        Return tidligste

    print(f"DEBUG: Ingen gyldige datoer funnet.")
    return None

def skrap_og_oppdater():
    Kilder = [
        {
            "navn": "Vestnorsk Filmsenter",
            "url": "https://vestnorskfilm.no/hva-skjer/frist-vestnorsk-filmsenter"
        },
    ]

    For kilde in kilder:
        Try:
            Print(f"Skraper {kilde['navn']}...")
            Response = requests.get(kilde['url'])
            Soup = BeautifulSoup(response.text, 'html.parser')
            
            Elementer = soup.find_all(['p', 'h1', 'h2', 'h3', 'li'])
            Full_tekst = " ".join([el.get_text(separator=' ') for el in elementer])
            
            Print(f"DEBUG: Utdratt tekstlengde for {kilde['navn']}: {len(full_tekst)} tegn")
            
            Funnet_frist = finn_tidligste_dato(full_tekst)
            
            If funnet_frist:
                Print(f"Fant tidligste frist for {kilde['navn']}: {funnet_frist}")
                Doc_ref = db.collection(u'users').document(u'default_用戶').collection(u'orders').document(kilde['navn'])
                Doc_ref.set({
                    'title': f"Søknadsfrist - {kilde['navn']}",
                    'status': 'Planlagt',
                    'deadline_text': funnet_frist
                }, merge=True)
            Else:
                Print(f"⚠️ Kunne ikke finne spesifikk dato for {kilde['navn']}")

        Except Exception as e:
            Print(f"Feil ved skraping av {kilde['navn']}: {e}")

    With open("oppdatering_logg.txt", "w") as f:
        F.write("Oppdatering fullført.")

if __name__ == '__main__':
    Skrap_og_oppdater()
