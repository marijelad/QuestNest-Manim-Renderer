# Google Drive — jednokratno povezivanje (bez VS Code)

QuestNest Render Studio v3.1 može direktno da pošalje svaki tehnički validiran MP4 sa GitHub runnera na tvoj Google Drive, bez preuzimanja na računar. Opcije u web panelu:
- **GitHub ZIP** — prethodni način.
- **Google Drive — pojedinačni MP4** — GitHub renderuje, zatim direktno uploaduje MP4 i prateće opise. Finalni MP4 ZIP se ne čuva kao dodatni artefakt ako transfer uspe.
- **Google Drive + GitHub ZIP** — oba odredišta.
- **Samo engleski opisi** — ne pokreće Manim, TTS ili video render; čita Python izvor.
- **Pošalji MP4 na Drive** kod završenog zadatka — transfer postojećih GitHub artefakata bez ponovnog renderovanja, dok su artefakti dostupni.

Google Drive upload radi u posebnom GitHub poslu koji ne izvršava lekcije. Pristup je ograničen na Google Drive fajlove koje aplikacija kreira/koristi (scope **drive.file**). Ne tražimo pristup celom Drive-u, YouTube-u ili Gmail-u.

## 1. Google Cloud projekat

1. Otvori https://console.cloud.google.com/ i prijavi se **Google nalogom na koji želiš da stižu video-snimci**.
2. Na vrhu izaberi **Select a project → New project**.
3. Project name: `QuestNest Render Studio` (ID može biti drugi). Klikni Create i izaberi novi projekat.
4. Idi na **APIs & Services → Library**, potraži **Google Drive API** i klikni Enable. Direktno: https://console.cloud.google.com/apis/library/drive.googleapis.com
5. Proveri da je Drive API enabled na pravom projektu.

## 2. OAuth consent konfiguracija

1. U Google Cloud meniju otvori **Google Auth Platform** (ili APIs & Services → OAuth consent screen). Klikni Get started ako se nudi.
2. Branding: App name = QuestNest Render Studio, User support email = tvoj Google email, contact email = tvoj email. Sačuvaj.
3. Audience: za lični Gmail odaberi **External**. Ako si u Workspace organizaciji i interni nalog je podržan, možeš izabrati Internal. Dodaj svoj Google nalog pod **Test users** dok je aplikacija u Testing.
4. Data Access → Add or remove scopes. Dodaj samo:
   ```
   https://www.googleapis.com/auth/drive.file
   ```
   Ne biraj puni `https://www.googleapis.com/auth/drive` scope.
5. Sačuvaj.

Važno: za External aplikaciju u statusu Testing, Google refresh token za Drive obično ističe posle 7 dana. Za dugotrajan autonomni rad koristi odgovarajući publishing status **In production** na stranici Audience kada si spremna i ako Google/organizacija to dozvoljava. Poštuj eventualne zahteve verifikacije. Ako ostaneš u Testing, obnovi refresh token nakon isteka. Token nije garantovano neograničen: može se opozvati ili isteći iz drugih razloga.

## 3. OAuth Client ID (Web application)

1. Google Auth Platform → **Clients** → Create client.
2. Application type: **Web application**.
3. Name: `QuestNest Drive uploader`.
4. U **Authorized redirect URIs** dodaj tačno:
   ```
   https://developers.google.com/oauthplayground
   ```
5. Ne dodaj svoj javni GitHub Pages sajt kao redirect URI; Google OAuth se u ovoj konfiguraciji ne izvršava na javnom sajtu.
6. Klikni **Create**.
7. Sačuvaj vrednosti OAuth Client ID i Client Secret na sigurnom mestu. Nemoj ih slati u chat, dodavati u kod ili stavljati u website repository.

## 4. Dobij refresh token koji GitHub koristi kada si offline

1. Otvori zvanični Google OAuth 2.0 Playground: https://developers.google.com/oauthplayground (bez dodatnih query parametara).
2. Klikni zupčanik (OAuth 2.0 configuration).
3. Uključi **Use your own OAuth credentials**. Unesi Client ID i Client Secret iz koraka 3. Koristi server-side OAuth i offline access, prompt consent ako je ponuđeno.
4. U Step 1 unesi scope:
   ```
   https://www.googleapis.com/auth/drive.file
   ```
5. Klikni **Authorize APIs**, izaberi svoj Google nalog, proveri traženu dozvolu, pa odobri.
6. U Step 2 klikni **Exchange authorization code for tokens**.
7. Kopiraj **Refresh token**, ne kratkotrajni Access token. Čuvaj ga kao lozinku.
8. Proveri da zaista koristiš svoje OAuth credentials: podrazumevani Playground refresh token može biti automatski opozvan posle 24 sata. Ako si u Testing, pravilo od 7 dana i dalje može važiti.

Ako Google odbije autorizaciju: proveri da li se prijavljuješ nalogom koji je test user, da je redirect URI ispravan, da je Drive API omogućen i da tvoja organizacija dopušta OAuth aplikaciju. Ne pokušavaj da zaobiđeš organizacijske ili Google bezbednosne politike.

## 5. Sačuvaj 3 vrednosti u GitHub renderer repository-u (Actions secrets)

Otvori svoj [QuestNest-Manim-Renderer](https://github.com/marijelad/QuestNest-Manim-Renderer/settings/secrets/actions) (ne website). Renderer je javan, pa koristi samo javne materijale; GitHub Actions secrets se ne objavljuju u repozitorijumu.

1. Settings → **Secrets and variables → Actions → Secrets**.
2. Klikni **New repository secret**.
3. Kreiraj tri tajne tačno ovih imena:

| Name | Secret value |
| --- | --- |
| GOOGLE_DRIVE_CLIENT_ID | tvoj OAuth Client ID |
| GOOGLE_DRIVE_CLIENT_SECRET | tvoj OAuth Client Secret |
| GOOGLE_DRIVE_REFRESH_TOKEN | refresh token iz Step 2 |

Za svaku klikni Add secret. Ne stavljaj vrednosti u Repository variables (varijable nisu tajne), render.yml, .env, input ZIP ili javni Pages sajt. Ako promeniš token, klikni Update samo za tu tajnu.

Google tajne dostupne su posebnom delivery koraku i proveri konfiguracije pre rendera. Ne šalju se Manim render procesu ni web browseru. Tvoj postojeći GitHub fine-grained PAT i dalje služi samo za pokretanje i pregled GitHub zadataka.

## 6. Prvi mali test

1. Oba repozitorijuma su nadograđena na v3.1; otvori web panel.
2. Otvori svoj Pages sajt i poveži renderer svojim postojećim GitHub tokenom.
3. Izvor: Postojeće u repository-u; source: example.py; 854×480, 15 FPS, 1 runner i 1 proces; narration original.
4. Isporuka: **Google Drive — pojedinačni MP4**.
5. Klikni Pokreni u oblaku i potvrdi da želiš upload u Drive.
6. Sačekaj da GitHub prihvati zadatak. Posle toga možeš zatvoriti browser ili isključiti računar.
7. Kada se završi, klikni **Opisi / Drive** → **Otvori My Drive**. Folder se automatski kreira u My Drive kao `QuestNest - [naziv zadatka] - run [ID]`.
8. Unutra treba da budu MP4, social_metadata.html/CSV/JSON i izveštaj. Ako je Drive upload uspešan, sajt prikazuje broj potvrđenih MP4 fajlova. Aplikacija proverava veličinu i MD5 koji Google vrati, a lokalni MP4 je prethodno prošao SHA-256 proveru.
9. Ako API transfer ne uspe, GitHub nudi **QuestNest-MP4-Fallback** artefakt (ako su video-fajlovi renderovani i objedinjeni). Tako rezultat nije izgubljen zbog pogrešnog OAuth tokena. Nije poslat automatski nigde drugde.

**Nemoj** odmah pokrenuti svih 75 lekcija. Prvo probaj malu lekciju i potvrdi da je folder nastao na pravom nalogu, zatim jednu pravu QuestNest lekciju. Proveri raspoloživi Google Drive prostor i GitHub Actions storage. I kada biraš Drive-only, privremeni shard artefakti su neophodni za transfer između runnera; čuvaju se 1 dan.

## 7. Slanje već završenog MP4 bez ponovnog renderovanja

Na web panelu pored završenog zadatka klikni **Pošalji MP4 na Drive**. Potvrdi transfer. Biće pokrenut poseban workflow `QuestNest Send Existing MP4 to Drive`, koji preuzima postojeće GitHub artefakte na runner, validira MP4 SHA-256 i šalje Google Drive-u. Ne pokreće Manim. Otvori link **Otvori delivery job**; kada se završi, u Summary je link My Drive; pronađi QuestNest folder prema originalnom run ID-u. Ako su već poslati identični fajlovi, upload se ne ponavlja.

Isto možeš preko GitHub sajta: Actions → QuestNest Send Existing MP4 to Drive → Run workflow → source_run_id. To je broj iz URL-a prethodnog završenog render zadatka `.../actions/runs/123456789` (ne run number sa liste). Ako su artefakti istekli ili obrisani, transfer nije moguć bez ponovnog rendera ili postojećeg MP4. Za stare Year 6–12 MP4 pakete koji su već u tvojoj ChatGPT Library, možeš ih i dalje preuzeti bez ponovnog rendera.

## 8. Opisi lekcija za YouTube i Social Media

Najbrže i potpuno bez GitHub Actions-a: [besplatan browser generator](https://marijelad.github.io/QuestNest-Render-Studio/descriptions.html). Za opise iz već renderovanog rezultata koristi panel. U v3.1 nema dodatnog AI API ključa. Generator koristi statičku analizu Python skripte (AST), uključujući QuestNest LESSON strukturu: naslov, godinu, temu, koncept, demonstraciju, primere i knowledge check. Ne izvršava skriptu kada je izabrano **Samo engleski opisi**.

- **Uz render:** automatski generiše opis za svaku detektovanu scenu.
- **Bez rendera:** izaberi kompletan Year ZIP, Isporuka → Samo engleski opisi. Ne pokreće Manim ili TTS. Koristi mali GitHub job samo za obradu teksta.
- U Red zadataka → Opisi / Drive izaberi konkretnu lekciju i klikni Kopiraj pored YouTube naslova, punog opisa, kratkog social caption, hashtagova ili zasebnih YouTube tags.
- Status i preview oznaka pomažu da ne objaviš skraćenu tihu probu kao kompletnu lekciju.
- Ako direktan web prikaz opisa nije dostupan, preuzmi QuestNest-Reports ili QuestNest-MP4 i otvori social_metadata.html. CSV je za masovni pregled, JSON za integraciju.

Opis je zasnovan na izvornom sadržaju i na engleskom je. Za generičke Python animacije bez LESSON strukture, koristi vidljivi statički tekst/naziv scene i označava da je potreban pregled. Generator ne izmišlja trajanje, glas, chapter markers, broj zadataka ili druge podatke koje ne može utvrditi iz izvornog koda. Proveri opis pre objavljivanja. Sajt ne šalje objave direktno na YouTube/social media.

**BONUS:** U ZIP-u postoji folder 04_READY_DESCRIPTIONS sa već generisanim opisima za svih 525 tvojih QuestNest lekcija Year 6–12. Otvori START_DESCRIPTIONS.html u browseru i kopiraj bez ikakvog GitHub pokretanja. Ovaj folder ne postavljaj u javni repository.

## 9. Bezbednost i rešavanje problema

- Google Drive folder se ne deli javno; samo nalog koji je odobrio scope, i eventualni korisnici kojima ga samostalno podeliš, imaju pristup.
- 401 / invalid_grant: token je istekao, opozvan ili ne odgovara Client ID/Secret. Ponovi korak 4 i ažuriraj refresh token secret.
- 403: proveri Google Drive API enable, scope drive.file, storage quota, Google consent i pravo naloga.
- GitHub write rezultat branch: ako direktni opisi nisu vidljivi, proveri Actions dozvole/pravo pisanja na privatnom repo-u. Workflow ima contents:write samo u delivery poslu za male opisne JSON rezultate u odvojenim qn-results granama. Tvoj PAT ostaje ograničen na isti repo.
- GitHub 404 na Pošalji MP4 na Drive: proveri da je .github/workflows/drive_existing.yml prenet na default branch.
- Ako više ne želiš automatski pristup: opozovi OAuth aplikaciju preko Google account security, a zatim ukloni tri repository secreta u GitHub Actions settings. Postojeći Drive video-fajlovi se ne brišu.
- GitHub minutes i storage, Google Drive prostor i API kvote zavise od naloga i plana. Ne garantujemo neograničene besplatne količine.
- Nikad ne postavljaj nepoznate Python skripte na svoj renderer. Koristi samo pouzdane skripte. Javni renderer ne objavljuje Google Drive folder ID ili file ID; nikada ne postavljaj tajne u javne fajlove.

Zvanični izvori:
- [Google Drive API: scopes](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
- [Google OAuth web application](https://developers.google.com/identity/protocols/oauth2/web-server)
- [Google OAuth consent screen](https://developers.google.com/workspace/guides/configure-oauth-consent)
- [Google OAuth Playground](https://developers.google.com/oauthplayground)
- [Google Drive resumable uploads](https://developers.google.com/workspace/drive/api/guides/manage-uploads)
- [GitHub Actions secrets](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions)
