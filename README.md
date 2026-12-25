# QuestNest Cloud Render Engine v2.0
GitHub-hosted Manim renderer. Python 3.12 + Manim CE 0.19.0 + Cairo + FFmpeg + LaTeX. Workflow je ručni (`workflow_dispatch`), pokreće se kroz GitHub Actions ili iz QuestNest web panela. Nije potreban lokalni računar za renderovanje.

Prvi render: Actions → QuestNest Render → Run workflow → source example.py, 854,480, 15 FPS, 1 shard, 1 worker. Preuzimanje: GitHub Actions run → Artifacts → QuestNest-MP4.

Privatne lekcije i ulaze drži u ovom privatnom repository-u. Web interfejs postavlja se zasebno. Uputstvo za kompletnu instalaciju nalazi se u originalnom ZIP-u (START_HERE.html / README_START_SR.md).

Za tehnički pregled rezultata vidi TEST_REPORT.md. Automatizovani testovi: python -m unittest discover -s tests -v (na serveru ovaj korak izvršava workflow).
