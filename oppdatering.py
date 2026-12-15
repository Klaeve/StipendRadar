import os

def main():
    print("Starter oppdatering av data...")
    # Legg til logikk for å hente eller oppdatere data her
    with open("oppdatering_logg.txt", "w") as f:
        f.write("Data oppdatert automatisk.")
    print("Oppdatering fullført.")

if __name__ == "__main__":
    main()
