import os
import unittest
from io import BytesIO
from unittest.mock import patch
from botocore.exceptions import ClientError
import api


class Fake:
    def __init__(self):
        self.data = {}

    def put_object(self, Bucket, Key, Body, **kw):
        self.data[Bucket, Key] = Body

    def get_object(self, Bucket, Key):
        if (Bucket, Key) not in self.data:
            raise ClientError({"Error":{"Code":"NoSuchKey"}}, "GetObject")
        return {"Body": BytesIO(self.data[Bucket, Key])}

    def delete_object(self, Bucket, Key):
        del self.data[Bucket, Key]

    def get_paginator(self, name):
        return self

    def paginate(self, Bucket, Prefix):
        for b, key in self.data:
            if b == Bucket and key.startswith(Prefix):
                yield {"Contents":[{"Key":key}]}


class Test(unittest.TestCase):
    @patch.dict(os.environ, META_BUCKET="meta", PHOTOS_BUCKET="photos.test")
    def test_cycle(self):
        fake = Fake()
        client = api.app.test_client()
        with patch.object(api, "store", return_value=api.Albums(fake)):
            self.assertEqual(client.post("/albums", json={}).status_code, 400)
            for name in ["Z", "A"]:
                result = client.post("/albums", json={"name": name})
                self.assertEqual(result.status_code, 201)
            self.assertEqual([a["name"] for a in client.get("/albums").json["albums"]], ["A","Z"])
            path = "/albums/" + result.json["id"]
            photos = path + "/photos"
            self.assertEqual(client.post(photos, json={"photo":"a","url":"http://127.0.0.1"}).status_code,400)
            with patch.object(api, "download", return_value=b"jpeg"):
                for i in range(2):
                    r = client.post(photos, json={"photo":"a","url":"https://example.org/a"})
                    self.assertEqual(r.status_code,201)
            self.assertEqual(len(client.get(photos).json["photos"]), 2)
            self.assertEqual(client.delete(photos+"/"+r.json["id"]).status_code,204)
            self.assertEqual(client.delete(path).status_code,204)
            self.assertEqual(client.get(photos).status_code,404)
            self.assertEqual(len(fake.data),1)
