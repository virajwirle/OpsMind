OpsMind | Prometheus | 58 public Markdown documents
Read corpus.jsonl for one UTF-8 JSON record per line. Split long documents into passages before embedding. Keep id and source for citations. Use category to filter or inspect coverage.
data/ contains byte-identical repository originals. Index either corpus.jsonl or data/ to avoid duplicates. Extract each pack to its own folder. IDs are distinct across packs. Markdown may reference external assets and site templates.
sources.json records revision URLs and SHA-256 checksums. Revision identifies the source snapshot. No product version is inferred.
tests/questions.jsonl contains six authored retrieval checks, outside the corpus. Expected IDs are examples, not exhaustive labels. The last question needs private records or live telemetry unavailable here.
Sources and credits
prometheus-operator/runbooks contributors at https://github.com/prometheus-operator/runbooks/tree/a685d14cf5128bb30e2bf935c3983decd772d885
prometheus/docs contributors at https://github.com/prometheus/docs/tree/2397028e2a89442aa38efd02d61b3c7cdff32b96
prometheus/prometheus contributors at https://github.com/prometheus/prometheus/tree/032e10b20723050d460ef9c273c4321e5af207b5
See licenses/ for repository licenses and notices.
