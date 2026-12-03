# Environment

| Item | Value |
|---|---|
| Language / runtime | Python 3.12 (developed on 3.12.10); the web app uses the exact pins in `requirements.txt` |
| Test runner | `unittest` (`python -m unittest discover -s tests -t .`) |
| Editor / IDE | Visual Studio Code |
| OS (author machine) | Windows 11 |
| Version control / CI | GitHub (`sysen5151-fall2026/TEAM-6`); GitHub Actions runs the suite on every push (`.github/workflows/tests.yml`, Python 3.12, `pip install -r requirements.txt`; the bus-index tests skip there because the feed is not committed) |
| GenAI coding assistants | Claude Code (Claude desktop app, model Claude Sonnet 5.5); ChatGPT (team use, to be recorded in docs/prompt-log.md when used) |
| Local language model for C.4 | Ollama 0.40.19 serving qwen2.5:1.5b (digest 65ec06548149, Q4_K_M, 986 MB, Apache License 2.0), optional, on the loopback address; switched on with `ECOCOMMUTE_EXPLAINER=local`. Recorded test: `docs/ch13/data/integration_results.json` (40 real replies, median 207 to 228 ms over three runs; 13 wrong replies contained). |
| Modeling tool | Innoslate (current export `docs/model/EcoCommute_11.7_C14_verification.xml`) |
| Deferred from the product description | Next.js, SQLite, Open-Meteo live calls, Vercel - see [adr/0001-initial-toolchain.md](adr/0001-initial-toolchain.md) |
