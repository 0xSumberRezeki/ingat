English | [Bahasa Indonesia](README.id.md)

# Ingat

**A local-first memory layer for AI agents: private by default, timeline-aware, and fluent in Indonesian.**

AI agents forget easily: long conversations thin out the context, and a
decision that was replaced mid-way often keeps being used because the
old version was never marked as obsolete. Cloud-based memory layers fix
that at a price you don't always need to pay: the user's memory data is
sent to third-party servers, and the agent is given the power to issue
its own credentials.

**Ingat** (Indonesian for "to remember") takes the opposite road:
memories are stored as plain text files on the user's own machine, old
facts are never overwritten — only marked *superseded* and kept
traceable — and its sentence extraction understands Indonesian patterns
from day one.

> Inspired by Mem0's temporal-memory concept (mem0ai/mem0, Apache-2.0);
> Ingat is an independent implementation written from scratch.

## Features

1. **Fully local-first.** Local file storage (JSONL + a JSON index) in
   a folder of the user's choice (default `~/.ingat/`). No cloud, no
   telemetry, not a single network call in the core code. Pure Python
   standard library — zero dependencies.
2. **Temporal reasoning.** Every memory has a status of `aktif`
   (active) or `digantikan` (superseded) and two-way links
   `menggantikan` ↔ `digantikan_oleh`. The `ganti` (replace) operation
   never erases history; searches return only the current state by
   default, and `riwayat` traces the full change chain of a fact from
   its first version to the latest.
3. **Indonesian extraction.** A pattern-based extractor recognises
   decision sentences ("saya putuskan…", "keputusannya…"), preferences
   ("saya suka…", "aku mau…"), rules ("jangan…", "selalu…", "tidak
   lagi…"), and facts — including simple relative date markers such as
   "hari ini" (today). *(Honestly: v0.1 is pattern-based, not an LLM.)*
4. **No automatic credentials.** There is no feature to create accounts
   or API keys. Nothing ever leaves the machine.

## Install

Requires Python ≥ 3.10.

```bash
git clone https://github.com/sumberrezeki-labs/ingat.git
cd ingat
pip install .
```

The `ingat` command is now available. The data folder can be chosen
with `--dir <folder>` or the `INGAT_DIR` environment variable.

## Usage

```console
$ ingat tambah "Saya suka kopi tubruk tanpa gula" --tag preferensi
Tersimpan:
[8718f7a5] (aktif, ...) [tag: preferensi]
  Saya suka kopi tubruk tanpa gula

$ ingat tambah "Keputusannya: posting contoh setiap hari pukul 19.00" --tag keputusan
Tersimpan:
[9b743330] (aktif, ...) [tag: keputusan]
  Keputusannya: posting contoh setiap hari pukul 19.00

$ ingat ganti 9b743330 "Keputusannya: posting contoh setiap hari pukul 20.00"
Memori 9b743330 digantikan (riwayatnya tetap tersimpan). Baru:
[7c8a5be6] (aktif, ...) [tag: keputusan]
  Keputusannya: posting contoh setiap hari pukul 20.00

$ ingat cari posting
[7c8a5be6] (aktif, ...) [tag: keputusan]
  Keputusannya: posting contoh setiap hari pukul 20.00
```

(The CLI speaks Indonesian; the outputs above are shown verbatim.)

Note that `cari` (search) only shows the **latest** decision. The old
one is not gone — it can be traced:

```console
$ ingat riwayat 7c8a5be6
[9b743330] (digantikan, ...) [tag: keputusan]
  Keputusannya: posting contoh setiap hari pukul 19.00
-> [7c8a5be6] (aktif, ...) [tag: keputusan]
->   Keputusannya: posting contoh setiap hari pukul 20.00
```

Extraction from free text:

```console
$ ingat ekstrak "Hari ini saya putuskan berangkat pukul enam. Saya suka suasana pagi. Jangan lupa membawa payung."
- (keputusan) Hari ini saya putuskan berangkat pukul enam.
- (preferensi) Saya suka suasana pagi.
- (aturan) Jangan lupa membawa payung.

$ ingat ekstrak --simpan "Aku mau fokus ke tema hewan bulan ini."
- (preferensi) Aku mau fokus ke tema hewan bulan ini.
  tersimpan sebagai [edd7cd5b]
```

Other commands: `ingat daftar [--semua]` (list), `ingat cari <word>
[--semua]` (search), `ingat statistik` (statistics).

## Data format

One memory = one JSON line in `memori.jsonl`:

```json
{"id": "7c8a5be6", "teks": "Keputusannya: posting contoh setiap hari pukul 20.00", "dibuat_pada": "2026-12-01T08:59:36+07:00", "status": "aktif", "menggantikan": "9b743330", "digantikan_oleh": null, "tag": ["keputusan"]}
```

`indeks.json` stores the list of active ids and status counts; it is
rebuilt automatically on every save. Because the format is plain text,
a memory store can be read, backed up, and audited with any tool —
including human eyes.

Search uses a simple keyword score (matching-word frequency + a tag
bonus), deterministic, with no embeddings.

## Honest limits

- v0.1 extraction is pattern-based (regex), not an LLM — sentences
  outside the known patterns can be missed or misclassified.
- Search is keyword scoring only; there is no semantic/embedding
  understanding yet.
- Relative date markers are limited to "hari ini" (today); "besok"
  (tomorrow), "minggu depan" (next week), and similar are not handled
  yet.
- File locking is POSIX-only: on Linux and macOS, writes from two
  processes to the same store are serialised with an exclusive lock
  (fcntl). On Windows there is no lock yet, so avoid writing to one
  store from two processes at once.

## Demo

A read-only web demo ships in `demo/`, outside the `ingat/` package so
the core keeps making no network calls. It uses only the Python
standard library and fixed sample data — search memories and follow a
fact's change history; no add, replace, delete, upload, or login.

```bash
python demo/server.py        # http://127.0.0.1:8765
```

![Demo: active memories](docs/demo/daftar-memori.png)

![Demo: fact history, Monday replaced by Tuesday](docs/demo/riwayat-fakta.png)

Screenshots rendered from the demo server's actual HTML output.
Deployment guide: [docs/deploy-demo.md](docs/deploy-demo.md).

## Tests

```bash
python3 -m unittest discover -s tests -v
```

33 tests, all passing (including 15 regression tests from the
10 December internal security review and 8 tests for the read-only demo).

## Roadmap for v0.2

- Optional local embeddings for semantic search (still no cloud).
- Richer Indonesian pattern extraction: full relative dates ("besok",
  "minggu depan", "bulan lalu"), double negation, compound sentences.
- Store export/import (JSON/CSV) and an `ingat ekspor` command.
- A fuller Python API for embedding in agents (context mode: inject a
  summary of active memories into the prompt).
- File locking on Windows (currently Linux/macOS only).

## License

Apache License 2.0 — see [LICENSE](LICENSE).
