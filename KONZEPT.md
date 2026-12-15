# zackstudio.eu — Konzept „Die Klappe"

Stand 13.12.2026. Siebter Anlauf, erstmals mit Blender/Cycles statt Echtzeit.

## Warum dieses Bild

Die Marke hat die Geschichte schon: **ZACK ist das Geräusch der Filmklappe.**
Die eigenen Vektoren sind Klappenteile (`z2-klappe` = Streifenbalken,
`z2-tafel` = Tafel mit Z-Ausschnitt, `z3-klinge` = das Z als Klinge).
Also keine Fabrikhalle, kein Fließband: **ein Objekt, ein Ort, eine Bewegung.**

Referenz-Niveau (CD-Shop): fotografischer Raum, ein echtes Objekt, Atmosphäre.
Deshalb: echte HDR-Aufnahme eines Filmstudios als Licht *und* Hintergrund,
Objekt mit Pfadverfolgung gerendert, Schattenfänger auf dem echten Boden.

## Die Bewegung (300 Bilder, 30 fps, per Scroll gescrubbt)

| Bild | Takt | Was passiert |
|---|---|---|
| 0–60 | **Ankunft** | Chrom-Klappe im dunklen Studio, Arm leicht geöffnet. Kamera umkreist langsam, Reflexe wandern. Kein Text. |
| 60–72 | **ZACK** | Der Arm schlägt zu. Lichtblitz, kurzer Ruck. Das ist der Name. |
| 72–160 | **Exploded view** | Die Klappe fährt in ihre Schichten auseinander — Rückplatte, Tafel, Balken, Arm — entlang der Marken-Schnittdiagonale. Dazwischen kommen **Hochformat-Platten** zum Vorschein: die Klappe war voller Clips. |
| 160–225 | **Schwarm** | Die Platten treiben in die Tiefe, die Kamera fliegt zwischen ihnen hindurch. Tiefenschärfe, Parallaxe gegen den echten Raum. |
| 225–285 | **Zusammensetzen** | Die Platten ziehen sich zusammen, verschmelzen — aus ihnen wächst das massive Chrom-**Z**. Die Clips *werden* die Marke. |
| 285–300 | **Stand** | Das Z steht im Licht. Die Seite schneidet hart ins TikTok-Outro (gebaut). |

Benanntes Effekt-Vokabular: exploded view · 3D parallax · depth of field ·
Partikel/Dunst im Licht · Blitzschnitt · Chrom mit echten Spiegelungen.

## Technik

- **Blender 4.2 LTS, Cycles, OIDN-Denoiser.** Lokal (Intel-Mac, 2 Kerne) nur
  Testbilder in 640 px. Volle Sequenz in **GitHub Actions** (öffentliches
  Repo `Flappes992/zackstudio-web`, unbegrenzte Minuten), zehn Teile parallel.
- Auflösung **2560 × 1440 bei 30 fps.** Nicht 4K60: Cycles auf CPU würde dafür
  das 16-fache kosten. Fürs Scrubbing zählt die Bildzahl pro Scrollweg, nicht
  die Bildrate der Quelle — 300 Bilder auf neun Bildschirmhöhen sind flüssig.
- Umgebung: `ferndale_studio_01` (Poly Haven, CC0) als echtes `.hdr` — gleiches
  Bild beleuchtet das Chrom und steht als Hintergrund dahinter. Dadurch stimmt
  jede Spiegelung mit dem Raum überein; das ist der Unterschied zur Echtzeit.
- Boden: Schattenfänger, damit das Objekt im Foto steht statt davor zu schweben.
- Platten: 9:16-Chromrahmen mit leuchtender Fläche; Textur = `wand.mp4`
  (sechs echte Referenzclips als 3×2-Kachel, pro Platte eine Zelle).
- Kamera 40 mm, f/2.0, Bewegungsunschärfe 0,35.
- Ausgabe PNG → H.264 mit Schlüsselbild alle 5 Bilder (Scrubbing) + Hochformat-
  Fassung fürs Handy als zweiter Lauf.

## Ablauf

1. `render/klappe.py` — Szene komplett aus Code (reproduzierbar, Cloud-fähig).
2. Lokale Standbilder an den fünf Takten: 30 · 70 · 120 · 200 · 280. Ansehen,
   nachbessern. Erst dann Cloud.
3. Workflow `render.yml`: Teile von/bis, Artefakte einsammeln, ffmpeg.
4. Seite `web/`: Scroll-Scrub (schon gebaut), Outro-Schnitt (schon gebaut).

## Die Seite unter dem Helden — erster Vorschlag (13.12.2026)

Grundsatz: **Die ganze Seite spielt im selben Studio.** Der fotografierte Raum
des Helden läuft als Hintergrund weiter (Parallaxe beim Scrollen), Text steht
sparsam in der Didone (Bodoni Moda), Beschriftungen in Mono. Chrom nur für
Dinge, die man anfassen kann. Das gravierte Z ersetzt Nummerierungen und
Trennlinien. Viel Luft.

| # | Abschnitt | Was man sieht | Text (gesamt) |
|---|---|---|---|
| 1 | **Die Klappe** | Scroll-Sequenz, endet mit dem stehenden Z | keiner |
| 2 | **Vorher / Nachher** | Ein Roh-Take der Agentur links, der fertige Short rechts — ein Regler, den man zieht. Der stärkste Beweis, den es gibt: die Leistung in einer Geste. | „Rohmaterial" · „Fertig" |
| 3 | **Drei Stationen** | Drei Chromplatten im Raum (Exploded-View-Motiv aus dem Helden), je ein Wort und eine Zeile | „Material — Sie senden den Rohschnitt, wir übernehmen den Rest." · „Schnitt — In Ihrem Stil. Unter Ihrem Namen." · „Ausspielung — Fertig für jede Plattform, im Takt Ihrer Kunden." |
| 4 | **Referenzen** | Bild-Akkordeon: sechs bis acht Hochformat-Paneele, die sich beim Zeigen öffnen und abspielen. Kein Raster. | Kundenname je Paneel |
| 5 | **Für Agenturen** | Eine Aussage, ein Chromknopf, der dem Cursor folgt | „Günstiger als Ihr eigener Cutter." · eine Zeile zu Kapazität unter dem eigenen Namen · „Gespräch anfragen" |
| 6 | Fuß | Impressum, Datenschutz, Kontakt | minimal |

Regeln bleiben: keine Preise, kein Wort über KI, kein Wort über repetitive
Stile. Abschnitt 2 und 4 brauchen echtes Kundenmaterial — bis dahin eigene
Referenzclips als Platzhalter.

Warum diese Reihenfolge: erst Gefühl (1), dann Beweis (2), dann Verständnis
(3), dann Vertrauen (4), dann Handlung (5). Jeder Abschnitt ein Bild, kein
Abschnitt braucht Erklärung.

## Inhaltliche Regeln (unverändert)

Keine Preise. Kein Wort über KI. Kein Wort über repetitive Schnittstile.
Text nur außerhalb der Bühne, so wenig wie möglich.

## Aktualisierung 15.12.2026 — Conversion-Umbau

Die frühere Ausrichtung auf Social-Media-Agenturen und White-Label ist überholt.
Aktuelle Zielgruppe sind **Personenmarken mit eigenem Rohmaterial** (Podcast,
YouTube, Webinar oder Talking-Head-Clips).

Das Angebot auf der Seite ist jetzt konkret:

- **20 fertige Shorts pro Monat für 1.000 €**
- Auswahl der stärksten Momente, Schnitt und Captions im eigenen Stil
- fertige Dateien für TikTok, Instagram Reels und YouTube Shorts
- Probeclip aus echtem Material vor dem Abo-Start
- kein Posting und keine Kanalbetreuung

Die Regeln „keine Preise“ und „Für Agenturen“ gelten damit nicht mehr.
Weiterhin gilt: kein Wort über KI und keine Erklärung repetitiver Schnittstile.
Der nächste Conversion-Schritt ist ein echter Buchungslink; bis dahin führt
der CTA zu einem Anfrageformular, das eine E-Mail vorbereitet. Echte
Beispiel-Shorts sollten die illustrierte Wandlungs-Sektion ergänzen oder
ersetzen, sobald freigegebenes Material vorliegt.
