"""Storage service for file uploads (S3-compatible)."""

import logging
import uuid
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class StorageService:
    """Handles file uploads to S3-compatible storage."""

    @staticmethod
    async def upload_file(
        file_data: bytes,
        filename: str,
        content_type: str = "application/octet-stream",
        folder: str = "uploads",
    ) -> str:
        """
        Upload a file to S3 storage and return the URL.
        Falls back to local storage if S3 is not configured.
        """
        unique_name = f"{folder}/{uuid.uuid4().hex}_{filename}"

        if settings.S3_BUCKET_NAME and settings.S3_ACCESS_KEY_ID:
            try:
                import boto3
                s3_client = boto3.client(
                    "s3",
                    region_name=settings.S3_REGION,
                    aws_access_key_id=settings.S3_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
                    endpoint_url=settings.S3_ENDPOINT_URL,
                )
                s3_client.put_object(
                    Bucket=settings.S3_BUCKET_NAME,
                    Key=unique_name,
                    Body=file_data,
                    ContentType=content_type,
                )
                if settings.S3_ENDPOINT_URL:
                    return f"{settings.S3_ENDPOINT_URL}/{settings.S3_BUCKET_NAME}/{unique_name}"
                return f"https://{settings.S3_BUCKET_NAME}.s3.{settings.S3_REGION}.amazonaws.com/{unique_name}"
            except Exception as e:
                logger.error("S3 upload failed: %s", e)
                raise

        # Local fallback
        import os
        local_dir = os.path.join("storage", folder)
        os.makedirs(local_dir, exist_ok=True)
        local_path = os.path.join(local_dir, f"{uuid.uuid4().hex}_{filename}")
        with open(local_path, "wb") as f:
            f.write(file_data)
        return f"/static/{local_path}"

    @staticmethod
    async def delete_file(file_url: str) -> bool:
        """Delete a file from storage."""
        if not file_url:
            return False
        try:
            if settings.S3_BUCKET_NAME and settings.S3_ACCESS_KEY_ID:
                import boto3
                s3_client = boto3.client(
                    "s3",
                    region_name=settings.S3_REGION,
                    aws_access_key_id=settings.S3_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
                    endpoint_url=settings.S3_ENDPOINT_URL,
                )
                key = file_url.split(f"{settings.S3_BUCKET_NAME}/")[-1]
                s3_client.delete_object(Bucket=settings.S3_BUCKET_NAME, Key=key)
            return True
        except Exception as e:
            logger.error("File deletion failed: %s", e)
            return False
