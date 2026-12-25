# QuestNest Cloud Render Engine v4.0 Social Free
GitHub-hosted Manim renderer with Google Drive delivery and static source-based social descriptions. Python 3.12 + Manim CE 0.21.0 + Cairo + FFmpeg + LaTeX. Workflow je ručni (`workflow_dispatch`), pokreće se kroz GitHub Actions ili iz QuestNest web panela. Nije potreban lokalni računar za renderovanje.

Prvi render: Actions → QuestNest Render → Run workflow → source example.py, 854,480, 15 FPS, 1 shard, 1 worker, lesson prazno, narration original. Za QuestNest ZIP prvo izaberi lesson 1 i narration quick (tiha dijagnostika), zatim original za punu lekciju sa TTS koji izvorni kod koristi. Preuzimanje: GitHub Actions run → Artifacts → QuestNest-MP4.

Ovaj renderer je trenutno javni: ulazi, grane, artefakti, opisi i logovi su javni. Nemoj učitavati privatne lekcije, podatke ili tajne. Standardni Linux runner u javnom repo-u je besplatan, uz GitHub uslove korišćenja i ograničenja. Web interfejs postavlja se zasebno. Za direktan Google Drive upload vidi [uputstvo](GOOGLE_DRIVE_SETUP_SR.md). Za besplatne opise bez Actions-a: [generator u web panelu](https://marijelad.github.io/QuestNest-Render-Studio/descriptions.html).

Za tehnički pregled rezultata vidi TEST_REPORT.md i TEST_REPORT_V21.md. Automatizovani testovi: python -m unittest discover -s tests -v (na serveru ovaj korak izvršava workflow).

Opcioni [Social Publisher — uputstvo](SOCIAL_SETUP_SR.md): YouTube, Facebook Page, Instagram Professional i Pinterest uz sopstvene OAuth dozvole. TikTok/X su ručne opcije.

Nova nebrendirana serija i responsive formati: [Real-Life setup](REAL_LIFE_SETUP_SR.md).
