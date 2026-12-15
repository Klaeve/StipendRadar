import os
import requests
from bs4 import BeautifulSoup
import firebase_admin
from firebase_admin import credentials, firestore

# Initialiser Firebase
# Du må laste ned en serviceAccountKey.json fra Firebase-konsollen
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

def hent_og_oppdater():
    try:
        url = "https://vestnorskfilm.no/hva-skjer/frist-vestnorsk-filmsenter"
        respons = requests.get(url)
        soup = BeautifulSoup(respons.text, 'html.parser')
        
        # Eksempel: Finn en spesifikk dato. 
        # Dette må tilpasses HTML-strukturen på den faktiske nettsiden.
        ny_frist = "2027-01-11" # Dette er eksempellogikk
        
        doc_ref = db.collection("users").document("default_user")
        doc_ref.set({
            "status": {
                "Vestnorsk Filmsenter – Utvikling og produksjon": "Planlagt"
            }
        }, merge=True)
        
        with open("oppdatering_logg.txt", "w") as f:
            f.write(f"Data oppdatert automatisk med frist: {ny_frist}")
            
    except Exception as e:
        print(f"Feil under oppdatering: {e}")

if __name__ == "__main__":
    hent_og_oppdater()
