from abc import ABC, abstractmethod
from typing import Optional
import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import ClientError
from supabase import create_client, Client
from app.config import settings
import io


class StorageBackend(ABC):
    @abstractmethod
    def upload_file(self, data: bytes, path: str, content_type: str) -> str:
        """Upload file and return storage path."""
        pass

    @abstractmethod
    def download_file(self, path: str) -> bytes:
        """Download file and return bytes."""
        pass

    @abstractmethod
    def get_presigned_url(self, path: str, expiry: int = 3600) -> str:
        """Get presigned URL for temporary access."""
        pass

    @abstractmethod
    def delete_file(self, path: str) -> None:
        """Delete a file from storage."""
        pass


class MinIOStorage(StorageBackend):
    def __init__(self):
        self.bucket = settings.MINIO_BUCKET
        protocol = "https" if settings.MINIO_SECURE else "http"
        self.client = boto3.client(
            "s3",
            endpoint_url=f"{protocol}://{settings.MINIO_ENDPOINT}",
            aws_access_key_id=settings.MINIO_ACCESS_KEY,
            aws_secret_access_key=settings.MINIO_SECRET_KEY,
            config=BotoConfig(signature_version="s3v4"),
            region_name="us-east-1",
        )
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except ClientError:
            self.client.create_bucket(Bucket=self.bucket)

    def upload_file(self, data: bytes, path: str, content_type: str) -> str:
        self.client.put_object(
            Bucket=self.bucket,
            Key=path,
            Body=data,
            ContentType=content_type,
        )
        return path

    def download_file(self, path: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=path)
        return response["Body"].read()

    def get_presigned_url(self, path: str, expiry: int = 3600) -> str:
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": path},
            ExpiresIn=expiry,
        )

    def delete_file(self, path: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=path)


class SupabaseStorage(StorageBackend):
    def __init__(self):
        self.client: Client = create_client(
            settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY
        )
        self.bucket = settings.MINIO_BUCKET  # reuse same bucket name setting

    def upload_file(self, data: bytes, path: str, content_type: str) -> str:
        self.client.storage.from_(self.bucket).upload(
            path=path,
            file=data,
            file_options={"content-type": content_type, "upsert": "true"},
        )
        return path

    def download_file(self, path: str) -> bytes:
        response = self.client.storage.from_(self.bucket).download(path)
        return response

    def get_presigned_url(self, path: str, expiry: int = 3600) -> str:
        response = self.client.storage.from_(self.bucket).create_signed_url(
            path, expiry
        )
        return response["signedURL"]

    def delete_file(self, path: str) -> None:
        self.client.storage.from_(self.bucket).remove([path])


def get_storage() -> StorageBackend:
    if settings.STORAGE_BACKEND == "supabase":
        return SupabaseStorage()
    return MinIOStorage()


# Singleton instance
_storage_instance: Optional[StorageBackend] = None


def storage() -> StorageBackend:
    global _storage_instance
    if _storage_instance is None:
        _storage_instance = get_storage()
    return _storage_instance
