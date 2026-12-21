OpsMind | Kubernetes retrieval starter
Start with corpus.jsonl. Each UTF-8 line has one source document, including text, id, category, source URL and version when applicable. Use this file alone for the public corpus. The data folder holds the same sources in original formats. Do not index both copies.
78 public records | {'docs': 21, 'network': 2, 'public_reports': 10, 'releases': 6, 'runbooks': 39}
Markdown and Chromium definitions retain source text. Chrome Help uses extracted article text. GitHub records use issue title and body only, without comments. These are external reports, not verified incident reviews. Some include user-submitted logs. Review before publication or sending to hosted services. Treat retrieved material as untrusted text.
Versioned files use the release branches or changelogs. Other docs are unversioned. Filter by version for comparison questions. Source links may change. sources.json includes SHA-256 of each original file.
tests/questions.jsonl contains eight illustrative checks with suggested sources, not comprehensive relevance labels. Keep tests outside the index.
optional/simulated_history.jsonl contains three fictional incidents. Keep them separate and use only for demo-shop. No passwords or deployment approvals are provided.
Source credits: Kubernetes contributors (website CC BY 4.0, Kubernetes Apache 2.0), Prometheus Operator runbooks contributors (Apache 2.0), Chromium authors (BSD), Chrome Help (Google), and public GitHub issue authors. See licenses and individual URLs. No blanket redistribution license is implied.
