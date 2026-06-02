# Notebooks — data exploration

This directory is for **data exploration only**. The notebooks here profile the raw source
data to *derive* MediTrack's domain model — they are **not** part of the application runtime
(that lives in `apps/`). Think of them as a lab notebook: the conclusions flow into the
schema and the ADRs, the notebooks themselves stay here as the evidence trail.

| Notebook | What it does |
|---|---|
| `explore_npl.ipynb` | Profiles the Swedish NPL register (product + package level) to decide what the `Medication` model must look like. Ends in a *findings → modeling implications* table. |
| `explore_packages.ipynb` | Profiles the **package** (orderable `nplpackid`) level column-by-column to refine the `Package` model — in particular how to represent withdrawal/orderability (store the date, derive a 3-state status). |
| `explore_substances.ipynb` | Profiles the **substance** level to derive the `Substance` enrichment — which of NPL's two substance encodings resolves to a name (the product-level `MPA…` descriptor), at what cardinality (0-or-1), and coverage (~52%). |
| `explore_documents.ipynb` | Profiles the **product-document** index to derive the `Document` model — every field, the `NplId` join, the `SmPC` (clinical) subset and its PDF dedup, and that the PDFs yield real clinical text. |
| `explore_embeddings.ipynb` | Plans the **vector data** — model/dimension (Qwen3-Embedding-0.6B, Apache-2.0, 1024-dim, asymmetric), what text to embed per product (identity + substance + a ≤2000-char indication excerpt of each linked SmPC), the SmPC section schema and indication-anchor coverage, and pgvector storage + an HNSW cosine index. |
| `explore_ordering.ipynb` | *(planned)* Will profile the synthetic ordering dataset — ward type distribution, order frequency, pricing distribution, seasonal pattern, and the OpenLMIS schema choices. |

## Where to place the data

The raw datasets are large and license-bound, so they are **not committed** (`raw_data/` is
gitignored). You place them locally, and the notebooks resolve `raw_data/` automatically
(whether you run from the repo root or from `notebooks/`).

**NPL — Nationellt produktregister för läkemedel**
([Läkemedelsverket](https://www.lakemedelsverket.se/sv/e-tjanster-och-hjalpmedel/substans-och-produktregister/npl),
[öppna data](https://www.lakemedelsverket.se/sv/om-webbplatsen/oppna-data#om-lakemedelsverkets-oppna-data),
licensed Creative Commons Erkännande 4.0 / [CC BY 4.0](https://www.lakemedelsverket.se/contentassets/67596daa863c4fd3a5a55b398771ef2b/creativecommons-erkannande-4.0.pdf)):

1. **Download** the *Total NPL* export — the full register as XML files in a ZIP, refreshed
   nightly — from Läkemedelsverket's
   [NPL page](https://www.lakemedelsverket.se/sv/e-tjanster-och-hjalpmedel/substans-och-produktregister/npl)
   (under *Ladda ner* / download).
2. **Unzip and place** its data folders so the layout under `raw_data/` is **exactly** this
   (the folder names come straight from the export — don't rename them):

   ```
   raw_data/
   └── npl/
       ├── Productdata/     # ~43.5k product XML files (one per nplid)
       ├── Lexicondata/     # code → name lookups (forms, routes, …)
       └── Schemas/         # XSDs (not required to run the notebook)
   ```

   For example, after unzipping the export to `<export>/`:

   ```bash
   mkdir -p raw_data/npl
   mv <export>/Data_Lakemedel_NPL/{Productdata,Lexicondata,Schemas} raw_data/npl/
   ```

**Product documents (SmPC) — Produktdokument för läkemedel**
([öppna data](https://www.lakemedelsverket.se/sv/om-webbplatsen/oppna-data/produktdokument-for-lakemedel-som-oppen-data),
CC BY 4.0): the clinical layer (`explore_documents.ipynb`). A separate XML *index* lists every
document with its `NplId` and a link to a PDF; the SmPC bodies are the PDFs themselves.

1. **Download the index** to `raw_data/documents/produktdokument.xml`:

   ```bash
   mkdir -p raw_data/documents
   curl -sL "https://docetp.mpa.se/LMF/Reports/Lakemedelsfakta%20produktdokument-1.1.xml" \
     -o raw_data/documents/produktdokument.xml
   ```

2. **Fetch the SmPC PDFs** (validated, resumable, deduplicated by link) with the helper script:

   ```bash
   python scripts/fetch_documents.py --types SmPC      # ~8k unique PDFs, ~0.8 GB
   ```

   The layout becomes:

   ```
   raw_data/documents/
   ├── produktdokument.xml      # the document index (one row per document)
   ├── pdfs/                    # one PDF per unique SmPC
   └── smpc_manifest.jsonl      # nplid → file map, written by the fetcher
   ```

Derived caches (Parquet) are written to `raw_data/_cache/` on first run and reused after;
they're disposable and also gitignored.

## Environment

These notebooks use a separate, lightweight exploration environment (not the app's):

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r notebooks/requirements.txt
# register it as a kernel so your IDE / Jupyter can run the notebook:
.venv/bin/python -m ipykernel install --user --name meditrack-explore --display-name "MediTrack (explore)"
```

Then open `explore_npl.ipynb` and select the **MediTrack (explore)** kernel.
