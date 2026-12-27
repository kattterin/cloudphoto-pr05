import os
from uuid import UUID
from uuid6 import uuid7
import boto3
from botocore.exceptions import ClientError
from contextlib import closing


def check(value):
    try:
        if str(UUID(value)) == value and UUID(value).version == 7:
            return value
    except ValueError:
        pass
    raise FileNotFoundError("Объект не найден")


class Albums:
    def __init__(self, client=None, base=None):
        self.meta = os.environ["META_BUCKET"]
        self.public = os.environ["PHOTOS_BUCKET"]
        self.base = base or "https://" + self.public
        self.s3 = client or boto3.client(
            "s3", endpoint_url="https://storage.yandexcloud.net",
            region_name="ru-central1",
            aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
            aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"])

    def read(self, key):
        try:
            with closing(self.s3.get_object(Bucket=self.meta, Key=key)["Body"]) as f:
                return f.read().decode()
        except ClientError as e:
            if e.response["Error"]["Code"] in ("NoSuchKey", "404"):
                raise FileNotFoundError("Объект не найден") from e
            raise

    def album(self, aid):
        return self.read("albums/" + check(aid))

    def create(self, name):
        uid = str(uuid7())
        self.s3.put_object(Bucket=self.meta, Key="albums/" + uid, Body=name.encode())
        return dict(id=uid, name=name)

    def photo(self, uid, name):
        return dict(id=uid, name=name, link=f"{self.base}/photos/{uid}")

    def items(self, aid=None):
        prefix = "albums/" if aid is None else f"photos/{check(aid)}/"
        results = []
        for page in self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.meta, Prefix=prefix):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                try:
                    uid = check(key[len(prefix):])
                except FileNotFoundError:
                    continue
                name = self.read(key)
                results.append(dict(id=uid, name=name) if aid is None else self.photo(uid, name))
        return sorted(results, key=lambda x: (x["name"], x["id"]))
    def upload(self, aid, name, data):
        self.album(aid)
        uid = str(uuid7())
        self.s3.put_object(Bucket=self.public, Key="photos/" + uid, Body=data, ContentType="image/jpeg")
        try:
            self.s3.put_object(Bucket=self.meta, Key=f"photos/{aid}/{uid}", Body=name.encode())
        except Exception:
            self.s3.delete_object(Bucket=self.public, Key="photos/" + uid)
            raise
        return self.photo(uid, name)

    def delete(self, aid, pid=None):
        self.album(aid)
        if pid is None:
            for item in self.items(aid):
                self.delete(aid, item["id"])
            self.s3.delete_object(Bucket=self.meta, Key="albums/" + aid)
        else:
            key = f"photos/{aid}/{check(pid)}"
            self.read(key)
            self.s3.delete_object(Bucket=self.public, Key="photos/" + pid)
            self.s3.delete_object(Bucket=self.meta, Key=key)
