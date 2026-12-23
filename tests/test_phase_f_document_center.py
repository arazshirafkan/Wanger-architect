from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.database import get_session
from wanger_architect.documents import advanced as advanced_routes
from wanger_architect.documents import routes as file_routes
from wanger_architect.documents.models import DocumentGroup, StoredFile
from wanger_architect.documents.processing import ProcessingResult, analyze_drawing_text
from wanger_architect.main import app
from wanger_architect.projects.models import Project
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import User


class MemoryStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        self.objects[key] = data

    async def get(self, key: str) -> bytes:
        return self.objects[key]

    async def delete(self, key: str) -> None:
        self.objects.pop(key, None)


@pytest.mark.asyncio
async def test_phase_f_preview_search_extraction_and_version_history(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner, other = User(), User()
    db_session.add_all([owner, other])
    await db_session.commit()
    storage = MemoryStorage()
    monkeypatch.setattr(file_routes, "get_storage", lambda: storage)
    monkeypatch.setattr(advanced_routes, "get_storage", lambda: storage)
    monkeypatch.setattr(
        advanced_routes,
        "extract_document",
        lambda data, content_type, run_ocr=True: ProcessingResult(
            "extracted", "FLOOR PLAN\nScale 1:100\nLiving room 6000 mm x 4000 mm",
            2, {"ocr_used": run_ocr},
        ),
    )

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: owner
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            uploaded = await client.post(
                "/api/v1/files",
                files={"upload": ("plan.pdf", b"%PDF-1.7 initial plan", "application/pdf")},
            )
            assert uploaded.status_code == 201
            file_id = uploaded.json()["id"]
            assert uploaded.json()["document_group_id"] is not None

            preview = await client.get(f"/api/v1/files/{file_id}/preview")
            assert preview.status_code == 200
            assert preview.content.startswith(b"%PDF-")
            assert preview.headers["content-disposition"].startswith("inline;")

            extracted = await client.post(f"/api/v1/files/{file_id}/extract")
            assert extracted.status_code == 200
            assert extracted.json()["status"] == "extracted"
            assert "FLOOR PLAN" in extracted.json()["text"]

            search = await client.get("/api/v1/files/search", params={"q": "FLOOR PLAN"})
            assert search.status_code == 200
            assert len(search.json()) == 1

            analysis = await client.post(f"/api/v1/files/{file_id}/analyze-drawing")
            assert analysis.status_code == 200
            assert analysis.json()["analysis"]["scale"] == "1:100"
            assert analysis.json()["analysis"]["drawing_types"] == ["floor_plan"]

            version = await client.post(
                f"/api/v1/files/{file_id}/versions",
                files={"upload": ("plan-revised.pdf", b"%PDF-1.7 revised plan", "application/pdf")},
            )
            assert version.status_code == 201
            assert version.json()["version_number"] == 2

            versions = await client.get(f"/api/v1/files/{file_id}/versions")
            assert versions.status_code == 200
            assert [item["version_number"] for item in versions.json()] == [2, 1]

            restored = await client.post(
                f"/api/v1/files/{file_id}/versions/{file_id}/restore"
            )
            assert restored.status_code == 201
            assert restored.json()["version_number"] == 3

            app.dependency_overrides[current_user] = lambda: other
            foreign_preview = await client.get(f"/api/v1/files/{file_id}/preview")
            foreign_search = await client.get("/api/v1/files/search", params={"q": "FLOOR PLAN"})
            foreign_versions = await client.get(f"/api/v1/files/{file_id}/versions")
            assert foreign_preview.status_code == 404
            assert foreign_search.status_code == 200
            assert foreign_search.json() == []
            assert foreign_versions.status_code == 404
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)


def test_drawing_text_analysis_extracts_only_candidates() -> None:
    result = analyze_drawing_text(
        "FLOOR PLAN\nScale: 1:100\nLiving room 6000 mm x 4000 mm\n"
        "Bedroom 3.2 m x 2.8 m\nمقطع A-A",
        3,
    )
    assert result["drawing_types"] == ["floor_plan", "section"]
    assert result["scale"] == "1:100"
    assert len(result["dimension_candidates"]) == 2
    assert "no CAD geometry" in result["limitations"][0]

def test_pdf_text_extraction_uses_local_poppler_adapter(monkeypatch: pytest.MonkeyPatch) -> None:
    from wanger_architect.documents import processing

    monkeypatch.setattr(processing, "_pdf_metadata", lambda data: (4, "A4"))
    monkeypatch.setattr(
        processing, "_command",
        lambda name, args, data=None, timeout=45: b"ROOM SCHEDULE",
    )
    result = processing.extract_document(b"%PDF-1.7 fixture", "application/pdf", run_ocr=False)
    assert result.status == "extracted"
    assert result.text == "ROOM SCHEDULE"
    assert result.page_count == 4


def test_image_ocr_uses_local_tesseract_adapter(monkeypatch: pytest.MonkeyPatch) -> None:
    from io import BytesIO

    from PIL import Image

    from wanger_architect.documents import processing

    buffer = BytesIO()
    Image.new("RGB", (20, 20), "white").save(buffer, format="PNG")
    calls: list[str] = []

    def fake_command(
        name: str, args: list[str], *, data: bytes | None = None, timeout: int = 45
    ) -> bytes:
        calls.append(name)
        return b"FLOOR PLAN"

    monkeypatch.setattr(processing, "_command", fake_command)
    result = processing.extract_document(buffer.getvalue(), "image/png", run_ocr=True)
    assert result.status == "extracted"
    assert result.text == "FLOOR PLAN"
    assert result.metadata["width"] == 20
    assert calls == ["tesseract"]


@pytest.mark.asyncio
async def test_project_documents_and_report_count_logical_versions_once(
    db_session: AsyncSession,
) -> None:
    owner = User()
    db_session.add(owner)
    await db_session.commit()
    project = Project(owner_id=owner.id, name="Versioned document project")
    db_session.add(project)
    await db_session.flush()
    group = DocumentGroup(owner_id=owner.id, project_id=project.id, title="Plan.pdf")
    db_session.add(group)
    await db_session.flush()
    db_session.add_all([
        StoredFile(
            owner_id=owner.id, project_id=project.id, document_group_id=group.id,
            version_number=1, storage_key="versioned/v1", original_name="Plan-v1.pdf",
            content_type="application/pdf", size_bytes=100, sha256="1" * 64,
        ),
        StoredFile(
            owner_id=owner.id, project_id=project.id, document_group_id=group.id,
            version_number=2, storage_key="versioned/v2", original_name="Plan-v2.pdf",
            content_type="application/pdf", size_bytes=120, sha256="2" * 64,
        ),
    ])
    await db_session.commit()

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: owner
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            documents = await client.get(f"/api/v1/projects/{project.id}/documents")
            report = await client.get(f"/api/v1/projects/{project.id}/report")
            assert documents.status_code == 200
            assert len(documents.json()) == 1
            assert documents.json()[0]["name"] == "Plan-v2.pdf"
            assert report.status_code == 200
            assert report.json()["documents_count"] == 1
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)
