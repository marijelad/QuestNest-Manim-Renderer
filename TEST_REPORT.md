# Izveštaj testiranja — 25.12.2026

Testirano u Linux okruženju, Python 3.12, stvarni Manim Community 0.19.0, Cairo, FFmpeg/FFprobe. Dependency constraints su iz verzija instaliranih u ovom testu.

| Provera | Rezultat |
|---|---|
| Python sintaksa | PROŠAO |
| Osam automatizovanih testova (AST, ZIP zaštita, obrada, cache, validacija, delimičan rezultat, ručni izbor i spajanje) | 8/8 PROŠLO |
| Instalacija Manim 0.19.0 i pip check | PROŠLO |
| Stvarno renderovanje jedne scene iz input/example.py | PROŠLO |
| Validacija MP4: H.264, 854×480, 15 FPS, 1,6 s, 18.934 bajta | PROŠLO |
| Ponovno renderovanje istog ulaza: validirani checkpoint preuzet umesto novog renderovanja | PROŠLO |
| Stvarni ZIP sa dve Python skripte, dve lokalno simulirane runner grupe | 2 MP4, 0 grešaka |
| Objedinjavanje dve grupe, CRC ZIP i SHA-256 provere | PROŠLO |
| Parsiranje GitHub Actions YAML i provera strukture workflow-a | PROŠLO |
| Stvarno pokretanje na GitHub-hosted runneru | NIJE TESTIRANO |
| MathTex/LaTeX primer | NIJE TESTIRANO (lokalni TeX paketi nisu kompletni) |
| Windows lokalno izvršavanje i sve QuestNest lekcije Year 6–12 | NIJE TESTIRANO |

Automatizovani testovi koriste test adapter umesto Manima za deo integracionih slučajeva, sa stvarnim FFmpeg MP4 fajlovima. Odvojeno je uspešno izvršeno i pravo Manim renderovanje navedenih scena kroz isti render.py ulaz.

U examples/verified_output/ se nalazi stvarno generisan primer MP4 i JSON izveštaj grupnog testa. Originalni test skriptovi su input/example.py i examples/smoke_geometry.py. Za GitHub prvi test koristi input/example.py, zatim jednu svoju lekciju sa MathTex formulama i svim resursima pre renderovanja cele godine.

Ovo je Preview: lokalno testiran renderer sa GitHub workflow konfiguracijom, ne tvrdnja da je već izvršen na GitHub serveru.
