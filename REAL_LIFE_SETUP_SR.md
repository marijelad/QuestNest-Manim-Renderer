# Real-Life Maths Notebook Edition v7.0

**525 lekcija, 12 primera po lekciji, 6.300 zadataka sa rešenjima (5.250 dodatnih).**
- Sedam kompletnih kurseva, Year 6 do Year 12. Raniji nebrendirani primeri su sačuvani, a novi zadaci izvedeni su iz istih nastavnih tema i dostavljenih generatora sa novim vrednostima, kontekstima i proverama. Podaci su skriptovani, bez AI API ključa.
- Izgled: topli drveni sto, beležnica sa blagom mrežom, teget tekst, tirkizni naslovi, koralni detalji, zlatno polje za odgovor, napredak. Bez logotipa u lekcijama. Dizajn je posebno prilagođen za landscape i vertikalni 9:16; nije samo prikaz isečen iz drugog formata.
- Više rada: 6 vođenih primera, 3 predviđanja postupka, 2 samostalne vežbe i 1 izazov. Rešenja su podeljena na čitljive korake sa pauzama i vizuelnim proverama kad postoje podaci za odgovarajući dijagram. 525 originalnih proceduralnih 3D kontekstualnih ilustracija (nisu stvarne fotografije), plus grafici, šeme, tabele i novi notebook izgled.
- Glas ostaje en-US-AndrewNeural (+0%). Naracija se dobija u vreme rendera, sada uz grupisanje kratkih tekstova i precizne vremenske markere, bez zamenskog glasa. Ako servis odbije zahtev, ishod nije objavljiv. Potrebna je mreža na cloud runneru; nema muzičke podloge i nema dodatnog AI API ključa.
- Primeri su provereni strukturnim i matematičkim invariantima; nema tačnih tekstualnih duplikata u skupu 6.300 zadataka ili tačnog podudaranja sa pitanjima u sedam starih arhiva. Ovo nije nezavisna profesorska recenzija niti globalna provera plagijata.
- Year 6 KS2/pre-GCSE; Years 7–9 KS3/priprema; Years 10–11 GCSE i označene nadogradnje; Year 12 post-GCSE/A-level priprema.

## Pokretanje

Na [Render Studio](https://marijelad.github.io/QuestNest-Render-Studio/) odaberi ugrađeni Notebook katalog, godinu i jednu lekciju, Original i željenu rezoluciju. **Quick** je samo kratka tiha dijagnostika, ne video za objavu. Landscape 1920×1080 ili 1280×720, mobile 1080×1920. Novi sadržaj ima znatno više koraka; trajanje videa zavisi od naracije i pauza. Obrada sve 75 lekcija u istom poslu može prekoračiti GitHub ograničenje od 6 sati.

Ugrađena serija radi na standardnim javnim GitHub runnerima, bez računara i VS Code-a. Stari kursevi i MP4 fajlovi ostaju netaknuti. Ako lokalno želiš pokretanje, koristi kompletan raspakovan Year folder sa `shared` i `assets`: `python -m manim render -r 1920,1080 --fps 30 path/to/lesson.py RealLifeLesson`.

Automatski Facebook red ostaje pauziran dok se ne reši prethodno odbijanje API objave. Ne čuvaj tokene u ZIP-u, kodu ni javnim repozitorijumima.
