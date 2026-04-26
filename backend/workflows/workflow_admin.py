"""
Workflow III — Knowledge Base Administration
Simpan dokumen ke KB dan query data yang sudah tersimpan.
"""
from crewai import Crew, Task, Process
from agents.master_agent import master_agent
from agents.admin_agent import admin_agent


def store_document(content: str, doc_id: str, metadata: dict = None) -> str:
    """Simpan dokumen ke knowledge base — panggil tool langsung, tanpa agent."""
    import json
    from tools.chromadb_tool import kb_store

    payload = json.dumps({
        "content":  content,
        "doc_id":   doc_id,
        "metadata": metadata or {},
    }, ensure_ascii=False)

    return kb_store.run(payload)


def query_knowledge_base(query: str) -> str:
    """Query knowledge base untuk informasi yang relevan."""
    task = Task(
        description=f"Cari dan ambil informasi relevan dari knowledge base untuk: '{query}'",
        expected_output="Ringkasan informasi relevan yang ditemukan di knowledge base.",
        agent=admin_agent,
    )
    crew = Crew(
        agents=[admin_agent],
        tasks=[task],
        process=Process.sequential,
        verbose=True,
    )
    return crew.kickoff()


if __name__ == "__main__":
    store_document(
        content="Contoh dokumen penawaran harga dari vendor XYZ untuk sistem radar.",
        doc_id="vendor_xyz_quotation_001",
        metadata="category=quotation,vendor=XYZ,year=2026",
    )
    print(query_knowledge_base("penawaran harga radar"))
