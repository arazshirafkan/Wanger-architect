from __future__ import annotations

import pytest
from botocore.exceptions import ClientError

from wanger_architect.documents.storage import S3ObjectStorage


class FakeS3:
    def __init__(self, *, versioning: str = "", delete_succeeds: bool = True) -> None:
        self.versioning = versioning
        self.delete_succeeds = delete_succeeds
        self.objects = {"users/u/file": b"file"}
        self.delete_calls = 0

    def get_bucket_versioning(self, **_: object) -> dict[str, str]:
        return {"Status": self.versioning} if self.versioning else {}

    def delete_object(self, *, Key: str, **_: object) -> None:
        self.delete_calls += 1
        if self.delete_succeeds:
            self.objects.pop(Key, None)

    def head_object(self, *, Key: str, **_: object) -> dict[str, str]:
        if Key not in self.objects:
            raise ClientError(
                {"Error": {"Code": "404", "Message": "Not Found"}},
                "HeadObject",
            )
        return {"ContentType": "application/octet-stream"}


@pytest.mark.asyncio
async def test_s3_delete_confirms_object_absence() -> None:
    storage = S3ObjectStorage.__new__(S3ObjectStorage)
    storage.bucket = "private"
    storage.client = FakeS3()
    await storage.delete("users/u/file")
    assert storage.client.objects == {}


@pytest.mark.asyncio
async def test_s3_delete_fails_closed_for_versioned_bucket() -> None:
    storage = S3ObjectStorage.__new__(S3ObjectStorage)
    storage.bucket = "private"
    storage.client = FakeS3(versioning="Enabled")
    with pytest.raises(RuntimeError, match="Versioned buckets"):
        await storage.delete("users/u/file")
    assert storage.client.delete_calls == 0


@pytest.mark.asyncio
async def test_s3_delete_retries_if_object_remains_present() -> None:
    storage = S3ObjectStorage.__new__(S3ObjectStorage)
    storage.bucket = "private"
    storage.client = FakeS3(delete_succeeds=False)
    with pytest.raises(RuntimeError, match="Object still exists"):
        await storage.delete("users/u/file")
