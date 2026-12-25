# QuestNest Social Publisher v4.0 — rad iz GitHub oblaka

Ovo je opcioni dodatak postojećem rendereru. Objavljivanje je isključeno po podrazumevanom podešavanju. Ne traži lokalni Python, VS Code, AI ključ ili pretplatu za standardni GitHub runner u javnom repozitorijumu. Platforme imaju sopstvene uslove, limite i odobrenja.

**Važno:** ovaj renderer je javan, pa skripte, video artefakti i javni izveštaji nisu privatni. Koristi samo materijal koji imaš pravo da objaviš. API tajne se čuvaju isključivo u [Actions Secrets](https://github.com/marijelad/QuestNest-Manim-Renderer/settings/secrets/actions). Nikada u Python fajlu, GitHub Pages sajtu, ZIP-u, chatu ili Repository variables. Ne šalji tajne nikome.

## 1. YouTube (YouTube Data API v3)

1. U [Google Cloud Console](https://console.cloud.google.com/) kreiraj ili izaberi svoj projekat.
2. Uključi [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com).
3. Google Auth Platform → Branding/Audience/Data access: podesi consent screen i svoj nalog kao test user ako je aplikacija u Testing. Za trajnu upotrebu proveri publishing status; External Testing refresh token obično važi sedam dana.
4. Clients → Create OAuth client → Web application. Authorized redirect URI: `https://developers.google.com/oauthplayground`.
5. [OAuth 2.0 Playground](https://developers.google.com/oauthplayground): zupčanik → Use your own OAuth credentials; unesi svoj client ID i secret (ne u chat). U Step 1 zatraži **oba** scope-a:
   - `https://www.googleapis.com/auth/youtube.upload`
   - `https://www.googleapis.com/auth/youtube.readonly`
   Drugi scope služi samo da proverimo tačan kanal pre upload-a. Izaberi željeni YouTube kanal, uključujući odgovarajući Brand Account.
6. Authorize APIs → Exchange authorization code for tokens. Kopiraj Refresh token (ne Access token). Ako koristiš tuđe/podrazumevane Playground credentials token može brzo biti opozvan.
7. U Actions Secrets napravi:
   - `YOUTUBE_CLIENT_ID`
   - `YOUTUBE_CLIENT_SECRET`
   - `YOUTUBE_REFRESH_TOKEN`
   - `YOUTUBE_CHANNEL_ID` — ID svog kanala, vidi [YouTube advanced account settings](https://www.youtube.com/account_advanced). Renderer proverava da token pripada ovom kanalu.
8. Prva objava neka bude Private, jedan MP4. Izaberi Made for kids / Not made for kids prema ciljnoj publici konkretnog sadržaja. Obrazovni sadržaj nije automatski ni jedna ni druga kategorija. Pregledaj naslov/opis; za jedan video možeš ih izmeniti u panelu.

Zvanično: [Upload a Video](https://developers.google.com/youtube/data/guides/uploading_a_video), [minimum funkcionalnosti](https://developers.google.com/youtube/terms/required-minimum-functionality), [kvote](https://developers.google.com/youtube/data/determine_quota_cost), [audit](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits). YouTube sada navodi zasebnu podrazumevanu kvotu od 100 `videos.insert` poziva dnevno po projektu, ali tvoj kanal može imati dodatne niže limite. Ne zaobilazi ih. Javne objave zavise i od podešavanja naloga. Upload receipt ne znači da je video završio YouTube obradu.

## 2. Facebook Page i Instagram Professional

Koristi Meta Developer App i Facebook Login for Business. Instagram mora biti profesionalni (Business/Creator) nalog povezan sa Facebook stranicom za ovaj način direktnog binarnog upload-a.

1. Na [Meta for Developers](https://developers.facebook.com/apps/) otvori/kreiraj aplikaciju i podesi Facebook Login for Business uz odgovarajuće API proizvode/permissions.
2. Pravo na Facebook Page: osoba sa CREATE_CONTENT/full control. Meta zahteva odgovarajuće dozvole kao što su `pages_manage_posts`, `pages_read_engagement`, `pages_show_list` za izbor stranice; samo dozvole koje Meta traži za tvoj slučaj. Za Instagram: `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`. Po potrebi App Review, poslovna verifikacija/PPA i 2FA. Za vlastiti nalog sa odgovarajućom ulogom mogućnosti testiranja zavise od aplikacije.
3. U [Graph API Explorer](https://developers.facebook.com/tools/explorer/) izaberi svoju aplikaciju i odobri scope-ove. Koristeći Meta zvanične alate, dobavi Page access token sa potrebnim pravima; ne koristi app token umesto Page tokena. Proveri rok u [Access Token Debugger](https://developers.facebook.com/tools/debug/accesstoken/). Za dugoročno korišćenje prati Meta smernice za odgovarajući dugotrajni token; token može isteći/opozvati se.
4. Pronađi ID stranice i povezan Instagram business account ID, npr. dozvoljenim Graph API upitom `/{page-id}?fields=id,instagram_business_account` koristeći svoj Page token.
5. U Actions Secrets:
   - `META_PAGE_ACCESS_TOKEN`
   - `FACEBOOK_PAGE_ID` — samo za Facebook objavu
   - `INSTAGRAM_USER_ID` — samo za Instagram objavu
6. Izaberi samo mrežu koju želiš, prvo jedan puni video. Facebook šalje regularni Page video, ne story ili oglas. Instagram pravi Reels container, prenosi MP4 bez javnog Google Drive linka, čeka FINISHED pa poziva media_publish. U ovoj verziji Instagram kopija se prilagođava formatu 30 FPS H.264/AAC, ne menja originalni MP4 i ne seče lekciju. Lekcije van 3s–15 min ili preko 300 MB nakon konverzije se odbijaju. Vertikalni 1080x1920 je preporuka za Reels, ali matematički tekst proveri pre objave.
7. Meta API odgovor potvrđuje prihvatanje, ne garantuje javnu vidljivost ili završenu obradu. Proveri Page ili Instagram Content.

Zvanično: [Facebook Page videos](https://developers.facebook.com/docs/graph-api/reference/page/videos/), [Instagram Content Publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing), [Reel specifikacije](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media), [Meta access tokens](https://developers.facebook.com/documentation/facebook-login/guides/access-tokens/).

## 3. Pinterest

1. Koristi Pinterest business nalog, kreiraj board za lekcije.
2. U [Pinterest Developers](https://developers.pinterest.com/) kreiraj aplikaciju, zatraži pristup i prođi OAuth na svom nalogu. Potrebni scope-ovi su `pins:read`, `pins:write` i `boards:read` za proveru board-a. Za javne Pin-ove aplikaciji je potreban Standard access; Trial pinovi vidljivi su samo kreatoru.
3. Za prvi test generiši pristupni token kroz zvanični Pinterest authorization flow. Token mora odgovarati business nalogu/board-u. U Actions Secrets upiši:
   - `PINTEREST_ACCESS_TOKEN`
   - `PINTEREST_BOARD_ID` — numerički ID board-a
4. Renderer registruje video, šalje ga na Pinterest media upload URL bez bearer tokena, čeka status succeeded, vadi JPEG naslovnu sliku iz samog videa i kreira video Pin. Ovaj token se ne osvežava automatski: kad istekne, kroz zvanični OAuth flow pribavi novi i ažuriraj secret. Bez Standard access-a ne očekuj javnu objavu.

Zvanično: [Pinterest autentifikacija](https://developers.pinterest.com/docs/getting-started/set-up-authentication-and-authorization/), [Access tiers](https://developers.pinterest.com/docs/key-concepts/access-tiers/), [video Pin koraci](https://developers.pinterest.com/docs/work-with-organic-content-and-users/create-boards-and-pins/).

## 4. TikTok i X

Ne koriste se automatski:
- TikTok Direct Post zahteva aplikaciju za širu publiku, audit, prikaz konkretnog creator naloga, izbor privatnosti/interaction settings i eksplicitnu saglasnost za objavu. Interni privatni uploader za sopstvene naloge nije prihvatljiv kao Direct Post klijent po smernicama. Zato ne pokušavamo da zaobiđemo uslove. U panelu imaš [TikTok Upload](https://www.tiktok.com/upload) i copyable caption; završi objavu u zvaničnom TikTok interfejsu.
- X API se naplaćuje po korišćenju. Pošto koristiš samo besplatne servise, ne aktiviramo plaćeni automatski X API. Imaš [X Compose](https://x.com/compose/post) i copyable opis za ručnu objavu.
- [TikTok Content Sharing Guidelines](https://developers.tiktok.com/docs/en/content-sharing-guidelines), [X API pricing](https://docs.x.com/x-api/getting-started/pricing).

## 5. Kako koristiti

1. Otvori [QuestNest Render Studio](https://marijelad.github.io/QuestNest-Render-Studio/), poveži svoj GitHub fine-grained token (Contents read/write; Actions read/write). Za besplatne opise bez pokretanja koristi [generator](https://marijelad.github.io/QuestNest-Render-Studio/descriptions.html).
2. Učitaj pouzdanu Manim skriptu ili ZIP, izaberi render profil. U Isporuka odaberi ZIP ili Drive. Otvori **Opcionalno: objavljivanje na društvene mreže**, izaberi mreže i YouTube privatnost/publiku.
3. Broj videa po mreži 1–10, početni video 1 znači prva kompletna validna lekcija u izveštaju; 11 znači naredna grupa itd. Za jednu lekciju možeš prepraviti naslov/opis. Za batch koristi opis iz skripte i prethodno ga pregledaj.
4. Potvrdi da želiš objavu; novi render će pokrenuti poseban Social posao nakon renderovanja. Kada GitHub prihvati zahtev, računar može biti isključen. Bez izbora mreže Social posao se neće pokrenuti.
5. Za prethodno završen render (dok artefakti postoje): podesi iste opcije, pored zadatka klikni **Objavi na mrežama** i potvrdi. Poseban workflow preuzima i validira već generisan MP4 bez ponovnog Manim rendera. Za sledećih deset izmeni početni broj u panelu i pošalji prethodni run.
6. GitHub Actions → odgovarajući render/Social run → Summary i `QuestNest-Social-Report` artefakt. API receipt 'accepted' znači prihvaćeno na platformi. Proveri stvarnu obradu i vidljivost na platformi. Izveštaj javno ne izlaže post ID, URL ili token.
7. Za jedan stari test bez metadata iz Manim skripte, upiši naslov i opis ručno. Nepostojeći/istekli artefakti, skraćene quick probe i MP4 sa neispravnom SHA-256 kontrolom se ne objavljuju. Facebook i Pinterest automatski upload u ovoj verziji ograničen je na 200 MB po videu, uz limite platforme.
8. Ako je rezultat 'blocked_duplicate', isti MP4 SHA-256 i mreža već imaju Git ref rezervaciju `qn-social-lock/<platform>/<sha256>`. To sprečava duple objave posle prekida, čak i ako nema API odgovora. **Ne briši rezervaciju naslepo**: prvo u platformi proveri da li je video primljen/objavljen. Samo ako sigurno nije, ukloni tačno tu lock granu u GitHub Branches, pa pažljivo ponovi. Za nove videe limit/evidencija važi po sadržaju, ne po nazivu.
9. Uvek poštuj platformine limite i pravila protiv spama; ne šalji više nego što je dozvoljeno. Ne briši/menjaj postojeće postove preko ovog modula. Za test ne biraj sve mreže odmah. Nema automatskog X API naplaćivanja.

## Šta je testirano

Lokalni testovi provere konfiguracije, integriteta MP4, duplih zahteva i simuliranih zvaničnih API odgovora; browser kontrola sa simuliranim GitHub API. Nalozi, permissions, quota, stvarna objava i obrada na društvenim mrežama moraju se proveriti nakon autorizacije na tvom nalogu. Nije objavljen nijedan test video bez tvoje izričite akcije.
