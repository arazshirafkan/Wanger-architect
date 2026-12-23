from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Protocol
from urllib.parse import urlparse

import boto3  # type: ignore[import-untyped]
from botocore.config import Config as BotoConfig  # type: ignore[import-untyped]
from botocore.exceptions import ClientError  # type: ignore[import-untyped]

from wanger_architect.core.config import get_settings


class ObjectStorage(Protocol):
    async def put(self, key: str, data: bytes, content_type: str) -> None: ...
    async def get(self, key: str) -> bytes: ...
    async def delete(self, key: str) -> None: ...


class LocalObjectStorage:
    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        target = (self.root / key).resolve()
        if self.root not in target.parents:
            raise ValueError("Invalid storage key")
        return target

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self._path(key)
        await asyncio.to_thread(path.parent.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(path.write_bytes, data)

    async def get(self, key: str) -> bytes:
        return await asyncio.to_thread(self._path(key).read_bytes)

    async def delete(self, key: str) -> None:
        path = self._path(key)
        if path.exists():
            await asyncio.to_thread(path.unlink)


class S3ObjectStorage:
    def __init__(self) -> None:
        settings = get_settings()
        endpoint = settings.file_s3_endpoint.strip()
        parsed = urlparse(endpoint)
        if parsed.scheme != "https" or not parsed.netloc:
            raise RuntimeError("FILE_S3_ENDPOINT must be an HTTPS endpoint")
        if not settings.file_s3_bucket or not settings.file_s3_access_key.get_secret_value():
            raise RuntimeError("S3 bucket and credentials are required")
        self.bucket = settings.file_s3_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            region_name=settings.file_s3_region,
            aws_access_key_id=settings.file_s3_access_key.get_secret_value(),
            aws_secret_access_key=settings.file_s3_secret_key.get_secret_value(),
            config=BotoConfig(signature_version="s3v4", s3={"addressing_style": "path"}),
        )

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        await asyncio.to_thread(
            self.client.put_object, Bucket=self.bucket, Key=key, Body=data,
            ContentType=content_type, ServerSideEncryption="AES256",
        )

    async def get(self, key: str) -> bytes:
        response = await asyncio.to_thread(self.client.get_object, Bucket=self.bucket, Key=key)
        return await asyncio.to_thread(response["Body"].read)

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(self._delete_and_confirm, key)

    def _delete_and_confirm(self, key: str) -> None:
        versioning = self.client.get_bucket_versioning(Bucket=self.bucket).get("Status")
        if versioning in {"Enabled", "Suspended"}:
            raise RuntimeError(
                "Versioned buckets require a provider-specific permanent-version deletion adapter"
            )
        self.client.delete_object(Bucket=self.bucket, Key=key)
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code")
            if code in {"404", "NoSuchKey", "NotFound"}:
                return
            raise
        raise RuntimeError("Object still exists after storage delete request")


def get_storage() -> ObjectStorage:
    settings = get_settings()
    if settings.file_storage_backend == "local":
        if settings.app_env != "development":
            raise RuntimeError(
                "Local storage is disabled outside development; configure S3-compatible storage"
            )
        return LocalObjectStorage(settings.file_local_directory)
    return S3ObjectStorage()
