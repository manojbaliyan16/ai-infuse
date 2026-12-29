"""Other vector databases behind the same calls the app makes on Chroma.

It exists so the store can be changed with one setting (VECTOR_DB) while the rest of the app stays the same.
Chroma is the default and needs none of this. Qdrant has been run for real in its local mode.
Pinecone and Weaviate are written to their documented calls and have NOT been tried against a live service.
"""

# ⑦ Import ids, paths and the document type.
import os
import uuid
from functools import lru_cache

from langchain_core.documents import Document


# (96) The calls every other store shares.
class Store:
    """What: turns a few basic operations into the calls the app uses.

    Why: each database then only has to say how to save, query, list and delete.
    """

    def __init__(self, name, embeddings):
        """What: remembers the collection name and embedding model. Why: every call needs them.

        @param name: Collection name, one per user
        @param embeddings: The embedding model
        """
        self.name, self.embeddings = name, embeddings

    def add_texts(self, texts, metadatas, ids):
        """What: embeds the texts and saves them. Why: same call as Chroma's.

        @param texts: Chunk texts
        @param metadatas: One {"file", "page"} per text
        @param ids: One id per text
        """
        self._upsert(ids, self.embeddings.embed_documents(list(texts)), list(texts), list(metadatas))

    def get(self, where=None, include=None):
        """What: returns stored rows, all of them or one file's. Why: same shape as Chroma's get.

        @param where: {"file": name} to keep one file, or nothing
        @param include: Accepted for compatibility, everything is always returned
        @return: {"ids", "documents", "metadatas"}
        """
        rows = [row for row in self._rows() if not where or row[2]["file"] == where["file"]]
        return {"ids": [r[0] for r in rows], "documents": [r[1] for r in rows], "metadatas": [r[2] for r in rows]}

    def similarity_search_with_score(self, question, k):
        """What: returns the closest chunks with a distance, smaller is closer. Why: matches Chroma's scale.

        @param question: The question
        @param k: How many
        @return: A list of (chunk, distance)
        """
        found = self._query(self.embeddings.embed_query(question), k)
        return [(Document(page_content=text, metadata=meta), 2 - 2 * cosine) for text, meta, cosine in found]

    def similarity_search(self, question, k=4):
        """What: the same without distances. Why: same call as Chroma's.

        @param question: The question
        @param k: How many
        @return: A list of chunks
        """
        return [doc for doc, _ in self.similarity_search_with_score(question, k)]


# (98) Qdrant allows only one client for a folder in one program.
@lru_cache(maxsize=None)
def _qdrant_client(folder):
    """What: opens a Qdrant server if QDRANT_URL is set, otherwise local files. Why: one client per place.

    @param folder: Database folder for local mode
    @return: The client
    """
    from qdrant_client import QdrantClient
    url = os.getenv("QDRANT_URL")
    return QdrantClient(url=url, api_key=os.getenv("QDRANT_API_KEY")) if url else QdrantClient(path=os.path.join(folder, "qdrant"))


# (99) Qdrant.
class QdrantStore(Store):
    """What: stores one user's chunks in a Qdrant collection. Why: a production-grade store you can host."""

    def __init__(self, name, embeddings, folder):
        """What: opens the client and creates the collection if new. Why: Qdrant needs the vector size first.

        @param name: Collection name
        @param embeddings: The embedding model
        @param folder: Database folder
        """
        super().__init__(name, embeddings)
        from qdrant_client import models
        self.models, self.client = models, _qdrant_client(str(folder))
        if not self.client.collection_exists(name):
            size = len(embeddings.embed_query("size"))
            self.client.create_collection(name, vectors_config=models.VectorParams(size=size, distance=models.Distance.COSINE))

    def _upsert(self, ids, vectors, texts, metas):
        """What: saves points. Why: Qdrant ids must be UUIDs, so ours is kept in the payload.

        @param ids: Our ids
        @param vectors: Embeddings
        @param texts: Texts
        @param metas: Metadata
        """
        self.client.upsert(self.name, [
            self.models.PointStruct(id=str(uuid.uuid5(uuid.NAMESPACE_URL, i)), vector=v, payload={"id": i, "text": t, **m})
            for i, v, t, m in zip(ids, vectors, texts, metas)])

    def _rows(self):
        """What: reads every point, page by page. Why: scroll returns a limited number at a time.

        @return: A list of (id, text, metadata)
        """
        rows, offset = [], None
        while True:
            points, offset = self.client.scroll(self.name, limit=500, offset=offset, with_payload=True)
            rows += [(p.payload["id"], p.payload["text"], {"file": p.payload["file"], "page": p.payload["page"]}) for p in points]
            if offset is None:
                return rows

    def _query(self, vector, k):
        """What: finds the nearest points. Why: the store's own search.

        @param vector: Question vector
        @param k: How many
        @return: A list of (text, metadata, cosine)
        """
        points = self.client.query_points(self.name, query=vector, limit=k, with_payload=True).points
        return [(p.payload["text"], {"file": p.payload["file"], "page": p.payload["page"]}, p.score) for p in points]

    def delete(self, ids):
        """What: removes points by our ids. Why: document removal.

        @param ids: Our ids
        """
        self.client.delete(self.name, points_selector=[str(uuid.uuid5(uuid.NAMESPACE_URL, i)) for i in ids])


# (100) Pinecone. Not tried against the live service.
class PineconeStore(Store):
    """What: stores one user's chunks in a namespace of a Pinecone index. Why: a hosted store with no servers."""

    def __init__(self, name, embeddings, index=None):
        """What: connects to the index. Why: the namespace keeps users apart.

        @param name: Namespace
        @param embeddings: The embedding model
        @param index: A ready index object, used by tests
        """
        super().__init__(name, embeddings)
        if index is None:
            from pinecone import Pinecone
            index = Pinecone(api_key=os.environ["PINECONE_API_KEY"]).Index(os.environ["PINECONE_INDEX"])
        self.index = index

    def _upsert(self, ids, vectors, texts, metas):
        """What: saves vectors in groups of 100. Why: requests are limited in size.

        @param ids: Ids
        @param vectors: Embeddings
        @param texts: Texts
        @param metas: Metadata
        """
        rows = [{"id": i, "values": v, "metadata": {"text": t, **m}} for i, v, t, m in zip(ids, vectors, texts, metas)]
        for start in range(0, len(rows), 100):
            self.index.upsert(vectors=rows[start:start + 100], namespace=self.name)

    def _rows(self):
        """What: lists the ids, then fetches them. Why: Pinecone has no "return everything" call.

        @return: A list of (id, text, metadata)
        """
        rows = []
        for page in self.index.list(namespace=self.name):
            ids = [item if isinstance(item, str) else item.id for item in page]
            for key, vector in self.index.fetch(ids=ids, namespace=self.name).vectors.items():
                meta = vector.metadata
                rows.append((key, meta["text"], {"file": meta["file"], "page": int(meta["page"])}))
        return rows

    def _query(self, vector, k):
        """What: finds the nearest vectors. Why: the store's own search. The index must use cosine.

        @param vector: Question vector
        @param k: How many
        @return: A list of (text, metadata, cosine)
        """
        result = self.index.query(vector=vector, top_k=k, namespace=self.name, include_metadata=True)
        return [(m.metadata["text"], {"file": m.metadata["file"], "page": int(m.metadata["page"])}, m.score)
                for m in result.matches]

    def delete(self, ids):
        """What: removes vectors. Why: document removal.

        @param ids: Ids
        """
        self.index.delete(ids=list(ids), namespace=self.name)


# (101) Weaviate. Not tried against a live server.
class WeaviateStore(Store):
    """What: stores one user's chunks in a Weaviate collection. Why: a store with hybrid search of its own."""

    def __init__(self, name, embeddings, client=None):
        """What: connects and creates the collection if new. Why: one collection per user.

        @param name: Collection name
        @param embeddings: The embedding model
        @param client: A ready client, used by tests
        """
        super().__init__(name, embeddings)
        if client is None:
            import weaviate
            client = weaviate.connect_to_local(host=os.getenv("WEAVIATE_HOST", "localhost"))
        title = "C" + "".join(ch for ch in name if ch.isalnum())
        if not client.collections.exists(title):
            from weaviate.classes.config import Configure
            client.collections.create(title, vector_config=Configure.Vectors.self_provided())
        self.collection = client.collections.get(title)

    def _upsert(self, ids, vectors, texts, metas):
        """What: replaces or inserts each object. Why: the same id must not be stored twice.

        @param ids: Our ids
        @param vectors: Embeddings
        @param texts: Texts
        @param metas: Metadata
        """
        for i, v, t, m in zip(ids, vectors, texts, metas):
            key, properties = str(uuid.uuid5(uuid.NAMESPACE_URL, i)), {"ref": i, "text": t, **m}
            if self.collection.data.exists(key):
                self.collection.data.replace(uuid=key, properties=properties, vector=v)
            else:
                self.collection.data.insert(uuid=key, properties=properties, vector=v)

    def _rows(self):
        """What: walks through every object. Why: listing documents and keyword search need all of them.

        @return: A list of (id, text, metadata)
        """
        return [(o.properties["ref"], o.properties["text"], {"file": o.properties["file"], "page": int(o.properties["page"])})
                for o in self.collection.iterator()]

    def _query(self, vector, k):
        """What: finds the nearest objects. Why: the store's own search. Distance is 1 - cosine.

        @param vector: Question vector
        @param k: How many
        @return: A list of (text, metadata, cosine)
        """
        from weaviate.classes.query import MetadataQuery
        objects = self.collection.query.near_vector(near_vector=vector, limit=k, return_metadata=MetadataQuery(distance=True)).objects
        return [(o.properties["text"], {"file": o.properties["file"], "page": int(o.properties["page"])},
                 1 - o.metadata.distance) for o in objects]

    def delete(self, ids):
        """What: removes objects. Why: document removal.

        @param ids: Our ids
        """
        for i in ids:
            self.collection.data.delete_by_id(str(uuid.uuid5(uuid.NAMESPACE_URL, i)))


# (97) Open the chosen store.
def open_store(kind, name, embeddings, folder):
    """What: returns the store named by VECTOR_DB.

    Why: one place decides which database is used.

    @param kind: "qdrant", "pinecone" or "weaviate"
    @param name: Collection name
    @param embeddings: The embedding model
    @param folder: Database folder
    @return: The store
    """
    if kind == "qdrant":
        return QdrantStore(name, embeddings, folder)
    if kind == "pinecone":
        return PineconeStore(name, embeddings)
    if kind == "weaviate":
        return WeaviateStore(name, embeddings)
    raise ValueError(f"VECTOR_DB must be chroma, qdrant, pinecone or weaviate. It is '{kind}'.")
