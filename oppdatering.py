import os
import re
import requests
from bs4 import BeautifulSoup
import firebase_admin
from firebase_admin import credentials, firestore

# Initialiser Firebase
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)

db = firestore.client()

def finn_dato_i_tekst(tekst):
    # Forbedret regex for å håndtere linjeskift eller flere mellomrom
    treff = re.search(r'(\d{1,2})\.\s+([a-zA-ZæøåÆØÅ]+)', tekst)
    if treff:
        dag = treff.group(1)
        maaned = treff.group(2)
        dato_streng = f"{dag}. {maaned}"
        print(f"DEBUG: Fant mulig dato: {dato_streng}")
        return dato_streng
    print(f"DEBUG: Ingen dato funnet i teksten.")
    return None

def skrap_og_oppdater():
    # Liste over nettsider og navn
    kilder = [
        {
            "navn": "Vestnorsk Filmsenter",
            "url": "https://vestnorskfilm.no/hva-skjer/frist-vestnorsk-filmsenter"
        },
        # Legg til flere kilder her etter samme mønster
    ]

    for kilde in kilder:
        try:
            print(f"Skraper {kilde['navn']}...")
            response = requests.get(kilde['url'])
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Hent all tekst fra paragrafer og overskrifter med mellomrom mellom elementer
            elementer = soup.find_all(['p', 'h1', 'h2', 'h3', 'li'])
            full_tekst = " ".join([el.get_text(separator=' ') for el in elementer])
            
            # Print utskrift for å verifisere teksten som leses
            print(f"DEBUG: Utdratt tekstlengde for {kilde['navn']}: {len(full_tekst)} tegn")
            
            funnet_frist = finn_dato_i_tekst(full_tekst)
            
            if funnet_frist:
                print(f"Fant frist for {kilde['navn']}: {funnet_frist}")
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
