# Local Markdown Search

Search a private Markdown knowledge base locally with SQLite FTS5, incremental indexing and ranked snippets.

**Status:** alpha · MIT license · self-contained CLI

[Quick demo](docs/demo.md) · [Report an issue](https://github.com/havocxdd/local-markdown-search/issues) · [Contribute](CONTRIBUTING.md) · [Roadmap](ROADMAP.md)

![Terminal demonstration; text version available in docs/demo.md](docs/demo.svg)

## Install directly from GitHub

With Git and Python installed, try the latest source without cloning manually:

```bash
python -m pip install "git+https://github.com/havocxdd/local-markdown-search.git"
local-markdown-search --help
```

Prefer isolated CLI tools? If you already use pipx, run `pipx install "git+https://github.com/havocxdd/local-markdown-search.git"`.

The project is not being advertised as a published PyPI package. For the included example files, clone the repository instead:

```bash
git clone https://github.com/havocxdd/local-markdown-search.git
cd local-markdown-search
python -m pip install .
```

## Who this is for

- Find notes across a folder without uploading the contents to any service.
- Re-index a documentation collection after edits and search it from scripts using JSON.


A dependency-free terminal search engine for your Markdown notes, docs and knowledge base. Search text entirely offline with SQLite FTS5; no embeddings API, hosted index, model or account required.

## Quick start

Requires Python 3.10+ and SQLite built with FTS5 (common in standard Python distributions).

```bash
python -m pip install .
local-markdown-search index examples/notes
local-markdown-search search "fresh coffee"
local-markdown-search search "water bottle" --phrase --json
```

With a custom database:

```bash
local-markdown-search index /path/to/notes --db notes.sqlite
local-markdown-search search "project budget" --db notes.sqlite --limit 20
```

## Features

- Index .md, .markdown and .mdx files recursively and skip hidden files and symlinks.
- Hash content to avoid rewriting unchanged entries.
- Remove deleted files from the index.
- Search all query words by default; use --phrase for contiguous words.
- Return BM25-ranked results with relative file paths, titles and match snippets; optional JSON output.
- Parameterized SQLite queries and literal query terms rather than arbitrary FTS operators.

Run the index command again after editing your notes. Each database belongs to one source directory. A file is limited to 2 MiB; read failures are skipped and may retain the last successfully indexed version.

## Privacy

The source files are never modified or sent anywhere. Your local SQLite database **contains copies of note text** and is not encrypted. Store it in a private directory, exclude it from Git and review backups. If you remove sensitive text or delete a file, rerun indexing; old text may still exist in the database's free pages or backups. Do not use this tool when you need verified secure erasure.

## Limitations

Lexical full-text search, not semantic search; punctuation and word segmentation follow SQLite's tokenizer. No automatic file watcher, GUI or cloud sync. If your SQLite build lacks FTS5, indexing fails with an error.

## Development

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

MIT license. Initial alpha.

## Related tools

- [agent-skill-lint](https://github.com/havocxdd/agent-skill-lint)
- [adb-fieldkit](https://github.com/havocxdd/adb-fieldkit)

[Find a beginner-friendly contribution](https://github.com/havocxdd/local-markdown-search/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22) or share a real reproducible use case.
