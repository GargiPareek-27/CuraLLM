# Model sources (retrieval study)

Candidate models for the M2 retrieval study. Nothing here has been downloaded or run yet. A model's licence says nothing certain about the terms of its training data, so re-check before any use beyond research.

Licences were read from each model's Hugging Face model card on 2026-12-11 (via search results of the card pages). Dimensions and length limits come from the cards and usage examples and must be confirmed when the model is first loaded.

| Model | Role | Licence on the model card | Notes |
|---|---|---|---|
| `BAAI/bge-small-en-v1.5` | dense bi-encoder, general English | MIT | 384-dimensional vectors; small enough for CPU. No medical specialisation. |
| `ncbi/MedCPT-Query-Encoder` and `ncbi/MedCPT-Article-Encoder` | dense bi-encoder pair, biomedical | public domain (as stated on the cards) | 768-dimensional vectors; the cards' usage examples cut queries at 64 tokens and articles at 512. Trained on PubMed search logs for literature search, whose queries come from professionals, so how well it handles lay questions about MedlinePlus text is untested. |
| `ncbi/MedCPT-Cross-Encoder` | reranker, biomedical | public domain (as stated on the card) | Same training background as above. |
| `cross-encoder/ms-marco-MiniLM-L6-v2` | reranker, general English | Apache-2.0 | Trained on the MS MARCO passage ranking data; the dataset has its own terms, which matter before any commercial use. |

Rules:

1. Record the exact model revision (commit hash) with every result.
2. Model weights are never committed to the repository.
3. A model is added to this table, with the card read and the date, before it is run.
