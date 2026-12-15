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

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'
}


def trekk_ut_frister(tekst, aar=2027):
    """
    Finner datoer i teksten og returnerer en sortert, unik liste med 'YYYY-MM-DD'.
    Prioriterer datoer som står i nærheten av ordet 'frist' / 'søknadsfrist'
    slik at vi unngår å plukke opp styremøte-datoer eller publiseringsdatoer.
    """
    # Normaliser alle typer mellomrom (inkludert &nbsp; og linjeskift)
    ren_tekst = re.sub(r'\s+', ' ', tekst)

    # 1. Prøv først å finne datoer rett etter "søknadsfrist" eller "frist"
    frist_treff = re.findall(
        r'(?:søknadsfrist|frist)[^0-9]{0,25}?(\d{1,2})\.\s*([a-zA-ZæøåÆØÅ]+)(?:\s*(\d{4}))?',
        ren_tekst,
        flags=re.IGNORECASE
    )

    # 2. Fallback: Hvis siden ikke skriver "frist" rett før datoen, hent alle datoer
    alle_treff = re.findall(
        r'(\d{1,2})\.\s*([a-zA-ZæøåÆØÅ]+)(?:\s*(\d{4}))?',
        ren_tekst
    )

    kandidater = frist_treff if frist_treff else alle_treff
    gyldige_datoer = set()

    for dag_str, maaned_str, funnet_aar in kandidater:
        maaned_navn = maaned_str.lower()
        if maaned_navn in MANEDER:
            maaned_nr = MANEDER[maaned_navn]
            dag_nr = int(dag_str)
            valgt_aar = int(funnet_aar) if funnet_aar else aar

            # Hopp over åpenbart gamle år hvis et eldre årstall står nevnt på siden
            if valgt_aar < aar:
                continue

            try:
                dato_obj = datetime(valgt_aar, maaned_nr, dag_nr)
                gyldige_datoer.add(dato_obj)
            except ValueError:
                continue

    sorterte = sorted(gyldige_datoer)
    iso_datoer = [d.strftime('%Y-%m-%d') for d in sorterte]

    print(f"DEBUG: Fant følgende fristdatoer ({'kun frist-treff' if frist_treff else 'alle datoer'}): {iso_datoer}")
    return iso_datoer


def hent_sidetekst(url):
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')

    # Fjern meny, bunntekst og skript så vi ikke plukker opp tilfeldige datoer derfra
    for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
        tag.decompose()

    main_content = soup.find('main') or soup.find('article') or soup.body or soup
    return main_content.get_text(separator=' ', strip=True)


def skrap_og_oppdater():
    """
    Kobler hver nettside direkte mot riktig 'id' i INITIAL_GRANTS i index.html.
    'runde_indeks': 0 betyr første frist på året, 1 betyr andre frist, osv.
    'min_maaned': sikrer at f.eks. en høstrunde kun plukker en dato fra august (8) eller senere.
    """
    kilder = [
        {
            "navn": "Vestnorsk Filmsenter",
            "url": "https://vestnorskfilm.no/hva-skjer/frist-vestnorsk-filmsenter",
            "koblinger": [
                {"grant_id": "vestnorsk-vaar-1", "min_maaned": 1, "maks_maaned": 3},
                {"grant_id": "vestnorsk-vaar-2", "min_maaned": 4, "maks_maaned": 6},
                {"grant_id": "vestnorsk-host",   "min_maaned": 8, "maks_maaned": 12},
            ]
        },
        {
            "navn": "Fritt Ord",
            "url": "https://frittord.no/nb/sok-stotte",
            "koblinger": [
                {"grant_id": "fritt-ord-jan", "min_maaned": 1, "maks_maaned": 2},
            ]
        },
        {
            "navn": "Kulturrom",
            "url": "https://kulturrom.no/",
            "koblinger": [
                {"grant_id": "kulturrom-vaar", "min_maaned": 1, "maks_maaned": 4},
                {"grant_id": "kulturrom-host", "min_maaned": 8, "maks_maaned": 10},
            ]
        },
    ]

    nye_frister = {}

    for kilde in kilder:
        try:
            print(f"\n--- Skraper {kilde['navn']} ({kilde['url']}) ---")
            tekst = hent_sidetekst(kilde['url'])
            print(f"DEBUG: Utdratt tekstlengde: {len(tekst)} tegn")

            datoer = trekk_ut_frister(tekst, aar=2027)
            if not datoer:
                print(f"⚠️ Ingen datoer funnet for {kilde['navn']}")
                continue

            for kobling in kilde["koblinger"]:
                grant_id = kobling["grant_id"]
                min_m = kobling.get("min_maaned", 1)
                maks_m = kobling.get("maks_maaned", 12)

                # Finn den tidligste datoen innenfor forventet sesong/månedsspenn
                match = next(
                    (d for d in datoer if min_m <= int(d.split('-')[1]) <= maks_m),
                    None
                )

                if match:
                    nye_frister[grant_id] = match
                    print(f"✅ Koblet {grant_id} -> {match}")
                else:
                    print(f"ℹ️ Fant ingen dato mellom måned {min_m} og {maks_m} for {grant_id}")

        except Exception as e:
            print(f"❌ Feil ved skraping av {kilde['navn']}: {e}")

    if nye_frister:
        # Lagre direkte til users/default_user -> customDeadlines slik index.html forventer!
        doc_ref = db.collection('users').document('default_user')
        doc_ref.set({
            'customDeadlines': nye_frister
        }, merge=True)
        print(f"\n🎉 Oppdaterte customDeadlines i Firebase med {len(nye_frister)} frister: {nye_frister}")
    else:
        print("\nIngen frister ble oppdatert i denne kjøringen.")

    with open("oppdatering_logg.txt", "w", encoding="utf-8") as f:
        f.write(f"Sist oppdatert: {datetime.utcnow().isoformat()}Z\n")
        for gid, d in nye_frister.items():
            f.write(f"{gid}: {d}\n")


if __name__ == '__main__':
    skrap_og_oppdater()
