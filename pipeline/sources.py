"""Access to the price files Israeli chains must publish under the food law."""
from __future__ import annotations

import gzip
import html
import http.cookiejar
import io
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

PORTAL = "https://url.publishedprices.co.il"
SHUFERSAL = "https://prices.shufersal.co.il/FileObject/UpdateCategory"
MAX_BYTES = 300_000_000


class Portal:
    """publishedprices.co.il: public usernames, empty passwords."""

    def __init__(self, user: str):
        jar = http.cookiejar.CookieJar()
        self.http = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        self._post("/login/user", username=user, password="", csrftoken=self._token("/login"))

    def _get(self, path: str) -> bytes:
        with self.http.open(PORTAL + path, timeout=90) as r:
            return r.read()

    def _post(self, path: str, **form: str) -> bytes:
        with self.http.open(PORTAL + path, urllib.parse.urlencode(form).encode(), timeout=90) as r:
            return r.read()

    def _token(self, path: str) -> str:
        m = re.search(r'name="csrftoken" content="([^"]+)"', self._get(path).decode("utf-8", "replace"))
        if not m:
            raise RuntimeError("no csrf token on " + path)
        return m[1]

    def list(self, search: str) -> list[dict]:
        raw = self._post("/file/json/dir", csrftoken=self._token("/file"), sEcho="1",
                         iDisplayStart="0", iDisplayLength="5000", sSearch=search, cd="/")
        return [{"name": f["fname"], "size": int(f["size"] or 0)} for f in json.loads(raw)["aaData"]]

    def download(self, name: str) -> bytes:
        return self._get("/file/d/" + urllib.parse.quote(name))


class Shufersal:
    def __init__(self, _user: str = ""):
        pass

    def list(self, search: str, store: str = "0", pages: int = 1) -> list[dict]:
        cat = {"PriceFull": 2, "Stores": 5}[search]
        out = []
        for page in range(1, pages + 1):
            q = urllib.parse.urlencode({"catID": cat, "storeId": store, "page": page})
            with urllib.request.urlopen(f"{SHUFERSAL}?{q}", timeout=60) as r:
                text = r.read().decode("utf-8", "replace")
            for url in re.findall(r'href="(https?://[^"]+\.gz[^"]*)"', text):
                url = html.unescape(url)
                out.append({"name": url.split("?")[0].rsplit("/", 1)[1], "url": url, "size": 0})
        return out

    def download_url(self, url: str) -> bytes:
        with urllib.request.urlopen(url, timeout=90) as r:
            return r.read()


def unpack(blob: bytes) -> bytes:
    if blob[:2] == b"\x1f\x8b":
        data = gzip.GzipFile(fileobj=io.BytesIO(blob)).read(MAX_BYTES)
    elif blob[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(blob))
        data = z.open(z.namelist()[0]).read(MAX_BYTES)
    else:
        data = blob
    if b"<!DOCTYPE" in data[:4000] or b"<!ENTITY" in data[:4000]:
        raise ValueError("unexpected DTD in price file")
    return data


def rows(xml: bytes, tag: str) -> list[dict]:
    """All <tag> elements as flat dicts with lower-cased keys."""
    return [{c.tag.lower(): (c.text or "").strip() for c in el}
            for el in ET.fromstring(xml).iter() if el.tag.lower() == tag]
