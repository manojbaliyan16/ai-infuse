"""The explanations shown on the "How it works" tab.

It exists to keep the wording apart from the code that runs the demos.
"""

# (113) Why retrieval exists and how the pipeline fits together.
WHY = """
A language model has four gaps: it stopped learning on a certain date, it never saw your private files,
it can state wrong things confidently, and it cannot say where a fact came from.

**RAG** (retrieval-augmented generation) works like an open-book exam. First find the few passages that matter,
then let the model answer from them.

**Why not train the model on your files instead (fine-tuning)?** It is slow and costly to repeat whenever a file
changes, it still cannot point to a source, and it can still make things up.

**The librarian picture.** You ask about a thick book. A good librarian does not hand you the whole book,
only the three pages that matter.

**Five boxes:** question → search → put the passages in the prompt → model → answer with sources.

**Two phases.** *Indexing* happens once per file: read, chunk, embed, store. *Querying* happens for every question:
embed the question, find the nearest chunks, ask the model. Nothing is retrained. Only the prompt changes.
"""

# (114) Vectors and similarity.
VECTORS = """
An **embedding** is a list of numbers that stands for the meaning of a text. Similar meanings get nearby lists.

Picture people placed by height and weight: similar builds sit close together. That is 2 numbers per person.
Text models use far more, because texts can be alike in many ways at once: 384 numbers in the model used here,
768 or 3072 in larger ones.

**Cosine similarity** measures the angle between two vectors, from -1 to 1. As a rough guide, above 0.7 is very
similar and below 0.3 is barely related. The exact values depend on the model.
"""

# (115) Chunking.
CHUNKS = """
One vector for a whole document blurs every topic together, so documents are cut into **chunks**.

Large chunks usually contain the answer somewhere (good recall) but carry a lot of other text (poor precision).
Small chunks are exact but can split a rule from its subject. **Overlap** repeats a little text so that something
on a boundary has a better chance of staying whole. It is not a guarantee.

**Fixed** cuts every N characters. **Recursive** tries paragraph, line and word breaks. **Semantic** starts a new
chunk when the topic changes. **Structure-aware** cuts at headings. On this app's test documents, recursive at 800
characters scored as well as or better than the rest.
"""

# (116) Vector databases.
STORES = """
A **vector database** does three things: add vectors, find the nearest ones to a query, and delete them.

Comparing a query with millions of vectors one by one is slow. **HNSW** builds a layered graph and hops toward the
closest region, so only a small part is checked. **IVF** first sorts vectors into groups and searches the nearest
groups. **FAISS** is a library that offers these methods.

| Store | Where it runs | Good for |
|---|---|---|
| Chroma | inside your program | prototypes and small apps (the default here) |
| Qdrant | local file or server | when you outgrow Chroma but want to host it |
| Pinecone | hosted service | no servers to run, paid |
| Weaviate | server or hosted | hybrid search built in |
"""

# (117) Better retrieval.
RANKING = """
The embedding model is a **bi-encoder**: it reads the question and each passage separately, so passage vectors can be
computed in advance. A **cross-encoder** reads the question and one passage together. It judges much better but must
run for every pair, so it only reorders about 25 candidates.

**BM25** ranks by shared words and is strong on codes and names. **Reciprocal rank fusion** merges the two lists by
adding 1 / (60 + rank) from each.
"""
