# Vaykeys

![Vaykeys](media/vaykeys.png)

**Vaykeys** is a lightweight Windows desktop tool for legal professionals. Press **Ctrl+Alt+B** in Outlook or Word,
type a client's surname, and Vaykeys finds that client's ID document, reads the standard intro word for word, and
pastes it at your cursor. In the same window, the scans with that name are listed below the intro: pick one
to attach it to the Outlook mail you are writing. Everything runs locally: documents are only read, never changed, and no data ever leaves
your computer.

▶ [Demo video](media/vaykeys_demo.mp4)

**Features**
- Ctrl+Alt+B: insert the intro, in Outlook and Word
- Same shortcut: attach a client's scan (e.g. a court order) to the Outlook mail you are writing
- Ctrl+Alt+S: browse all scans, newest first
- Search by surname, upper or lower case; similar names appear as you type
- Copies the text literally from the existing Word document (.doc, .docx, .docm, .txt)
- 100% local and read-only: no cloud, no changes to your files
- Three styles: Aurora, Daylight and Carbon

*Category: Productivity · Legal Tech · Text expander*

---

## Nederlands — Vaykeys 1.7

**De aanhef uit je bestaande ID-documenten, met één sneltoets op de plek van je cursor.**

## Zo werkt het
1. Zet je cursor in **Word** of **Outlook**, op de plek waar de aanhef moet komen.
2. Druk **Ctrl+Alt+B**. Er opent een klein venster.
3. Typ de **achternaam** en druk **Enter**. Hoofdletters of kleine letters maakt niet uit (`vermeulen` = `VERMEULEN`).
4. Klaar: de aanhef uit het document `ACHTERNAAM id` staat in je Word-document of mail.

Al **terwijl je typt** verschijnen de namen die passen. Zijn er **gelijkaardige namen** (bijv. `PEETERS id`,
`PEETERS Jan id`, `PEETERSEN id`), dan staat de exacte naam bovenaan en is ze al geselecteerd: druk Enter, of kies
een andere met ↑↓. Bij een tikfout stelt Vaykeys de namen voor die erop lijken. **Esc** sluit het venster.

## Scan als bijlage in Outlook
Met dezelfde sneltoets **Ctrl+Alt+B**:
1. Je schrijft een mail in **Outlook** (nieuwe mail of antwoord) en drukt **Ctrl+Alt+B**.
2. Typ de achternaam. Bovenaan staat de **aanhef**, daaronder de **scans** met die naam (nieuwste eerst).
3. **Enter** = aanhef invoegen. **↓ en Enter** = die scan als **bijlage** in je mail.

* De map **scans** zoekt Vaykeys de eerste keer zelf (naast je documenten, in Documenten, op het bureaublad of in
  OneDrive). Staat ze ergens anders, kies ze dan onder *Scan als bijlage in Outlook → Wijzigen…*.
* Alleen scans nodig? **Ctrl+Alt+S** toont al je scans, nieuwste bovenaan; meerdere tegelijk met **Shift+↓**.
* Outlook voegt een **kopie** toe aan de mail. De scan zelf wordt niet verplaatst, hernoemd of gewijzigd.
* Klassieke Outlook: de bijlage wordt rechtstreeks toegevoegd. Nieuwe Outlook of Outlook in de browser:
  Vaykeys plakt het bestand in je mail, wat ook een bijlage maakt.

## Snel
* Vaykeys onthoudt de lijst met ID-documenten (alleen in het geheugen) en vernieuwt die zelf op de achtergrond.
  Een nieuw document wordt dus ook gevonden zonder Vaykeys opnieuw te starten.
* Een aanhef die al eens gelezen is, staat meteen klaar. Wordt het document gewijzigd, dan leest Vaykeys het opnieuw.
* Voor oude `.doc`-bestanden houdt Vaykeys één verborgen Word open (alleen om te lezen). Het sluit vanzelf na
  10 minuten zonder gebruik. `.docx`-bestanden zijn het snelst.

## Wat Vaykeys wel en niet doet
* ✅ Zoekt **alleen** in de ingestelde map (standaard `Documenten\MIA\1voorlopig bewind`, inclusief submappen).
* ✅ Gebruikt **alleen documenten met de naam `achternaam id`** (bijv. `VERMEULEN id.doc`, `Van den Berg id.docx`).
  Andere documenten van dezelfde persoon, zoals een jaarverslag, worden nooit gebruikt.
* ✅ Neemt de tekst **letterlijk** over: vanaf *"Ik ben de bewindvoerder"* tot en met de punt na *"Vrederechter te …"*.
* ✅ Na het invoegen staat je **eigen klembord** weer zoals het was.
* ❌ Schrijft **zelf geen tekst**, vult niets aan en verbetert niets.
* ❌ Opent documenten **alleen om te lezen**. Ze worden nooit gewijzigd, opgeslagen of aangemaakt.
* ❌ Stuurt niets naar internet. Alleen de instellingen (map, sneltoetsen, stijl) worden lokaal bewaard.

## Installeren (Windows)
1. Installeer eenmalig **Python 3.11 of nieuwer** via python.org (vink *Add python.exe to PATH* aan).
2. Dubbelklik op **`Vaykeys starten.bat`**. De eerste keer duurt dat 1 à 2 minuten.
3. Vink in Vaykeys **Automatisch starten met Windows** aan. Dan staat het altijd klaar.
4. Snelkoppeling op het bureaublad (PowerShell, in de map van Vaykeys):
   `$s=(New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\Vaykeys.lnk"); $s.TargetPath="$PWD\.venv\Scripts\pythonw.exe"; $s.Arguments='"' + "$PWD\app.py" + '"'; $s.WorkingDirectory="$PWD"; $s.IconLocation="$PWD\vaykeys.ico"; $s.Save()`
   Vaykeys draait altijd maar één keer: start je het opnieuw, dan komt het bestaande venster naar voren.

Wil je een los programma zonder Python? Dubbelklik dan op **`Vaykeys bouwen (exe).bat`**.
Dat maakt `dist\Vaykeys\Vaykeys.exe`.

Oude `.doc`-bestanden worden via het geïnstalleerde Microsoft Word gelezen (alleen-lezen).
`.docx` en `.docm` lukken ook zonder Word.

## Instellingen in het venster
* **Map**: met *Wijzigen…* kies je een andere map. Vaykeys toont hoeveel (ID-)documenten het vindt.
* **Sneltoetsen**: standaard Ctrl+Alt+B (aanhef) en Ctrl+Alt+S (scan als bijlage). Klik in een vak en druk een
  andere combinatie in als je wilt.
* **Stijl**: Aurora (donker), Daylight (licht) of Carbon (zwart/limoen).
* **Pauzeren** zet de sneltoetsen tijdelijk uit. **Proberen** test het zoekvenster zonder iets in te voegen.
* Sluit je het venster, dan blijft Vaykeys werken (icoon rechtsonder bij de klok).

## Goed om te weten
* Draait Word of Outlook **als administrator**, start Vaykeys dan ook als administrator.
  Anders laat Windows het invoegen niet toe. De aanhef staat dan wel op het klembord en Ctrl+V werkt.
* Vaykeys is volledig nieuw geschreven en bevat geen code of onderdelen van andere programma's.

## License

MIT, see [LICENSE](LICENSE).
