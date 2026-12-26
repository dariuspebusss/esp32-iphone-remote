# Tutorial în română · de la cutie la primul gest

Ai nevoie de un Mac, un iPhone deblocat, placa Garsonal **ESP32-S3 N16R8** cu adaptor serial **CH343** și un cablu USB de date. Pentru primul test poți lăsa telefonul deconectat de la Mac. Verifică să ai pe placă inscripțiile COM și USB. Variantele cu alt cip serial pot arăta identic.

## Ce face fiecare piesă

Mac-ul îi spune plăcii unde să atingă ecranul sau ce tastă să apese. Placa trimite comenzile prin Bluetooth ca un dispozitiv de atingere și o tastatură. De aceea nu vezi cursor. Telefonul trimite imaginea direct la Mac, dacă alegi o sursă de imagine. Bluetooth-ul plăcii nu transportă poza.

## Pasul 1 · Încearcă programul pe Mac

1. Instalează [Python 3.13 pentru macOS](https://www.python.org/downloads/macos/) de la python.org. Pentru compilare ai nevoie și de instrumentele Apple. Dacă lipsesc, rulează `xcode-select --install` în Terminal și termină instalarea.
2. Pe GitHub apasă **Code → Download ZIP**. Dezarhivează. Deschide Terminal, scrie `cd ` cu un spațiu la final, trage folderul dezarhivat peste fereastră și apasă Return.
3. Rulează `bash Install.command`. La final trebuie să vezi `OK` la teste. Rulează apoi `bash Remote.command`.
4. Lasă **Demo** selectat și apasă **Connect**. Un clic în centrul dreptunghiului trimite o atingere simulată la aproximativ 5000, 5000. Ține apăsat pentru apăsare lungă sau trage între două puncte pentru swipe. Închide cu Esc.

## Pasul 2 · Pregătește placa nouă

Conectează Mac-ul la portul **COM** al plăcii. Celălalt port, USB, rămâne liber. Un cablu care doar încarcă nu funcționează. Poți folosi USB-C la ambele capete. Dacă placa are deja Touch v2, treci direct la pasul 3.

**Doar pentru o placă nouă, dedicată acestui proiect**, rulează `bash Flash.command`. Prima compilare descarcă mai mulți GB. Programul îți arată portul găsit. După ce îl verifici, scrie `FLASH` și apasă Return. Asta înlocuiește firmware-ul. O placă cu mai multe firmware-uri poate pierde configurația existentă. [Detalii despre compilare](FIRMWARE.md).

## Pasul 3 · Configurează telefonul

1. În **Configurări → Accesibilitate → Zoom** activează funcția Zoom. Imaginea trebuie să rămână la **1×**, cu toate marginile vizibile. Dacă apare mărită, atinge de două ori cu trei degete pentru a reveni la mărimea normală. Nu dezactiva comutatorul Zoom.
2. În **Accesibilitate → Atingere → AssistiveTouch**, lasă AssistiveTouch oprit pentru această configurație. Ține telefonul vertical. Folosește aspectul standard al afișajului.
3. În **Configurări → Bluetooth** alege **E32 Touch XR**, inclusiv dacă folosești SE. Confirmă asocierea. Pentru semnele de punctuație folosește tastatura fizică English (US).
4. Asigură-te că ai doar telefonul dorit asociat cu placa activă. Oprește celelalte plăci identice cât timp faci asocierea.

## Pasul 4 · Verifică tastatura și atingerea

Deschide o notiță locală goală, atinge textul și lasă cursorul de scriere acolo. Pornește `bash Remote.command`. Alege **Control only**, profilul `se` pentru SE 1, `xr` pentru XR sau `12` pentru iPhone 12. Pentru alt model introdu dimensiunile în puncte, de exemplu `393x852`. Apasă **Connect**. Bifează **Enable live input** după ce ai verificat telefonul. Scrie `Hello E32` în câmp și apasă **Type text**. Verifică pe iPhone dacă au apărut literele. Butonul Enter e separat.

Pentru gesturi, deschide manual pagina principală din Configurări și trage de jos în sus pe centrul dreptunghiului din aplicație. Dacă lista se mișcă, ai verificat și atingerea. Nu apăsa butoane importante până nu ai verificat pozițiile. **Esc** oprește sesiunea. Un gest deja transmis poate ajunge la final.

## Pasul 5 · Alege cum vezi ecranul

| Vrei să vezi | Ce faci |
|---|---|
| Poze prin cablu | Conectezi telefonul direct la Mac cu al doilea cablu. Confirmi Trust. Configurezi serviciul de dezvoltare conform [ghidului USB](SCREEN.md#usb-snapshots). Alegi **USB snapshots → Connect → Refresh USB image**. După patru secunde imaginea expiră. |
| Imagine continuă | Instalezi [dependențele AirPlay](SCREEN.md#airplay) și rulezi `bash AirPlay.command` o dată. Alegi **AirPlay → Connect**. Pe telefon deschizi Centrul de control → Oglindire ecran, alegi numele E32 din fereastră și introduci parola temporară. |
| Doar telecomandă | Alegi **Control only** și privești telefonul. Nu ai nevoie de conexiune USB între telefon și Mac. |

Pentru USB pe iOS 16 sau mai nou poate fi nevoie de Developer Mode. iOS 15 nu are acest comutator. Pentru Bluetooth și AirPlay, programul nu cere Developer Mode. Aplicațiile pot semnala capturile și oglindirea. Folosește dispozitive și imagini pentru care ai permisiune.

## Pasul 6 · Începe automatizarea

Închide fereastra. În Terminal rulează `.venv/bin/python -m examples.first_run`. Exemplul simulează text, tap și swipe. Pentru proba de tastare pe telefon, deschide din nou notița goală, rulează `.venv/bin/python -m examples.first_run --live --profile se` și confirmă cu `NOTE`. Înlocuiește `se` cu profilul tău.

Dacă ceva nu merge, începe cu [diagnosticarea](TROUBLESHOOTING.md). Pentru un asistent AI, deschide folderul proiectului și cere-i să citească [AGENTS.md](../AGENTS.md), să ruleze testele și să-ți arate întâi comanda în Demo.
