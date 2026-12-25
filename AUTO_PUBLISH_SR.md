# Automatske Facebook objave

Raspored je na 15 minuta, između 09:00 i 21:00 po vremenu u Srbiji (automatski CET/CEST). Prvo se proverava da li je prethodni posao završen. GitHub može odložiti početak; render može potrajati, pa nije garantovano da će video biti objavljen tačno u tom minutu. Upload započinje samo tokom dnevnog termina. Između potvrđenih objava ostavlja se najmanje 15 minuta.

- Redosled: Year 6, lekcija 1–75, zatim Year 7–12, ukupno 525.
- Facebook: originalni glas, 1280x720, 30 FPS, naslov, engleski opis i hashtagovi iz kataloga.
- Google Drive i ostale mreže nisu uključeni.
- Koriste se postojeći `FACEBOOK_PAGE_ID` i `META_PAGE_ACCESS_TOKEN` Actions secrets. Ne unosi ih u javni JSON.
- Standardni javni GitHub runner, jedan render istovremeno, artefakti se čuvaju jedan dan. Proveri ograničenja svog naloga.
- Dnevni termin i stanje se ponovo proveravaju pre slanja. Ako je aktivan običan render ili ručno objavljivanje, termin se preskače.
- Pre početka serije mora postojati potvrđena uspešna Facebook test-objava. Stanje je inicijalno isključeno.
- `AUTO_PUBLISH_STATE.json` prikazuje napredak. `accepted` su brojevi lekcija koje je Facebook API prihvatio. API potvrda nije garancija da je video završio obradu ili vidljiv na stranici.
- Ako je objava nejasnog ishoda, ostaje `pending` i red se zaustavlja. Nemoj brisati rezervaciju bez provere Facebook stranice. Ne pokušavaj ponovo dok nije utvrđeno da li je video već postavljen. Ako je prihvaćen, upiši broj u `accepted` i očisti `pending`; ako sigurno nije, pažljivo očisti rezervaciju i otkloni grešku; postojeća zaštita putem hash-a može i dalje blokirati identičan MP4.
- Za pauzu postavi `enabled` na `false` u javnom JSON-u ili isključi workflow u Actions. Zahtev za upload koji je već poslat nije moguće opozvati ovim podešavanjem.
- Nakon svih 525 prihvaćenih lekcija scheduler se sam zaustavlja (ne renderuje niti objavljuje).
- Ne objavljuj iste lekcije ručno paralelno sa automatikom. Red pamti svoje uspehe po broju lekcije, postojeći izdavač dodatno blokira isti MP4 po SHA-256.

[Actions](https://github.com/marijelad/QuestNest-Manim-Renderer/actions/workflows/auto_facebook.yml) | [Stanje reda](https://github.com/marijelad/QuestNest-Manim-Renderer/blob/main/AUTO_PUBLISH_STATE.json)
