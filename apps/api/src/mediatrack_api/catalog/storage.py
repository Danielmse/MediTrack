# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""Object storage for document blobs (SeaweedFS via the S3 API).

A document PDF is too large and too binary to live in a Postgres row, so the blob
goes here and the `Document` keeps only its `object_key`. boto3 talks to any
S3-compatible store; in development that is the SeaweedFS service in docker-compose.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from ..config import settings

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client


def s3_client() -> S3Client:
    """An S3 client pointed at the configured object store."""
    # boto3.client resolves to S3Client, but its huge overload set trips strict
    # pyright's "partially unknown" check; the annotation pins the real type.
    client: S3Client = boto3.client(  # pyright: ignore[reportUnknownMemberType]
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        config=Config(signature_version="s3v4"),
    )
    return client


def ensure_bucket(client: S3Client) -> None:
    """Create the documents bucket if it does not already exist (idempotent)."""
    try:
        client.head_bucket(Bucket=settings.s3_bucket)
    except ClientError as exc:
        # 404 = bucket absent → create it; anything else (403 auth, network) re-raises.
        code = exc.response.get("Error", {}).get("Code", "")  # pyright: ignore[reportUnknownMemberType, reportAttributeAccessIssue]
        if code not in ("404", "NoSuchBucket"):
            raise
        client.create_bucket(Bucket=settings.s3_bucket)


def put_pdf(client: S3Client, key: str, body: bytes) -> str:
    """Store a PDF blob under `key`; returns the key. Overwrites, so it is idempotent."""
    client.put_object(Bucket=settings.s3_bucket, Key=key, Body=body, ContentType="application/pdf")
    return key
