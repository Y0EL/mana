"""
ChromaDB Tool — vector database lokal untuk knowledge base.
Digunakan untuk store & retrieve hasil riset secara semantik.
Zero API key, berjalan 100% lokal.
"""
import os
import chromadb
from crewai.tools import tool

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_KB_DIR   = os.path.join(_BASE_DIR, "knowledge_base")

_client    = chromadb.PersistentClient(path=_KB_DIR)
_collection = _client.get_or_create_collection(name="gsp_knowledge_base")


@tool("ChromaDB Store")
def kb_store(input_json: str) -> str:
    """
    Simpan konten ke knowledge base.
    Input: JSON string dengan format: {"content": "...", "doc_id": "...", "metadata": {"key": "val"}}
    Output: konfirmasi penyimpanan.
    """
    import json
    data = json.loads(input_json)
    content  = data["content"]
    doc_id   = data["doc_id"]
    metadata = data.get("metadata", {})

    _collection.upsert(
        documents=[content],
        ids=[doc_id],
        metadatas=[metadata] if metadata else None,
    )
    return f"Tersimpan: {doc_id}"


@tool("ChromaDB Query")
def kb_query(query: str, n_results: int = 5) -> str:
    """
    Cari konten relevan di knowledge base menggunakan semantic search.
    Input: query string, n_results (jumlah hasil, default 5).
    Output: dokumen-dokumen paling relevan beserta metadata.
    """
    results = _collection.query(query_texts=[query], n_results=n_results)
    docs      = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    ids       = results.get("ids", [[]])[0]

    if not docs:
        return "Tidak ada data relevan ditemukan di knowledge base."

    output = []
    for i, (doc, meta, rid) in enumerate(zip(docs, metadatas, ids)):
        output.append(f"[{i+1}] ID: {rid}\nMeta: {meta}\n{doc[:500]}")
    return "\n---\n".join(output)


if __name__ == "__main__":
    import json
    payload = json.dumps({
        "content":  "Ini adalah test dokumen tentang radar pertahanan.",
        "doc_id":   "test_001",
        "metadata": {"category": "defense", "source": "test"},
    })
    print(kb_store.run(payload))
    print(kb_query.run("radar pertahanan"))
