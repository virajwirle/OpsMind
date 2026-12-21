OpsMind | Docker | 49 public Markdown documents
Read corpus.jsonl for one UTF-8 JSON record per line. Split long documents into passages before embedding. Keep id and source for citations. Use category to filter or inspect coverage.
data/ contains byte-identical repository originals. Index either corpus.jsonl or data/ to avoid duplicates. Extract each pack to its own folder. IDs are distinct across packs. Markdown may reference external assets and site templates.
sources.json records revision URLs and SHA-256 checksums. Revision identifies the source snapshot. No product version is inferred.
tests/questions.jsonl contains six authored retrieval checks, outside the corpus. Expected IDs are examples, not exhaustive labels. The last question needs private records or live telemetry unavailable here.
Sources and credits
docker/docs contributors at https://github.com/docker/docs/tree/093ee5b6fdaa0b986c53d67fcd24ba254d6459cb
See licenses/ for repository licenses and notices.
