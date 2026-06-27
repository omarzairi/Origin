import mongomock

from app.repositories.documents import DocumentsRepo


def make_repo() -> DocumentsRepo:
    coll = mongomock.MongoClient().db.documents
    return DocumentsRepo(coll)


def test_create_then_get_returns_pending_record():
    repo = make_repo()
    repo.create(
        file_id="f1", org_id="default", filename="a.pdf", mime="application/pdf",
        kind="pdf", size=10, storage_key="default/f1/a.pdf",
    )
    rec = repo.get("f1")
    assert rec is not None
    assert rec["status"] == "pending"
    assert rec["org_id"] == "default"
    assert rec["chunk_count"] == 0
    assert rec["created_at"] is not None


def test_set_status_updates_fields():
    repo = make_repo()
    repo.create(
        file_id="f2", org_id="default", filename="b.md", mime="text/markdown",
        kind="markdown", size=5, storage_key="default/f2/b.md",
    )
    before = repo.get("f2")["updated_at"]
    repo.set_status("f2", "indexed", chunk_count=3)
    rec = repo.get("f2")
    assert rec["status"] == "indexed"
    assert rec["chunk_count"] == 3
    assert rec["updated_at"] >= before


def test_get_unknown_returns_none():
    assert make_repo().get("nope") is None


def test_set_status_records_error():
    repo = make_repo()
    repo.create(
        file_id="f3", org_id="default", filename="c.pdf", mime="application/pdf",
        kind="pdf", size=7, storage_key="default/f3/c.pdf",
    )
    repo.set_status("f3", "failed", error="boom")
    rec = repo.get("f3")
    assert rec["status"] == "failed"
    assert rec["error"] == "boom"


def test_list_returns_org_docs_newest_first():
    import time
    repo = DocumentsRepo(mongomock.MongoClient().db.documents)
    for i in range(3):
        repo.create(
            file_id=f"f{i}", org_id="default", filename=f"doc{i}.md",
            mime="text/markdown", kind="markdown", size=10, storage_key=f"k{i}",
        )
        time.sleep(0.001)  # ensure different timestamps
    repo.create(
        file_id="other", org_id="acme", filename="x.md",
        mime="text/markdown", kind="markdown", size=10, storage_key="kx",
    )

    docs = repo.list("default")

    assert [d["_id"] for d in docs] == ["f2", "f1", "f0"]  # newest first
    assert all(d["org_id"] == "default" for d in docs)
