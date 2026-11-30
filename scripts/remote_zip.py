import io
import json
import urllib.request
import zipfile
from pathlib import Path

URL = 'https://aggreg-qa.s3.amazonaws.com/qampari_with_contexts.zip'
SIZE = 9191367104
ETAG = '"f8a09c986ada9c6a8d4454384263fb15-536"'

class RemoteZip(io.RawIOBase):
    def __init__(self, limit=2_000_000, start=0, length=SIZE):
        self.start = start
        self.length = length
        self.position = 0
        self.transferred = 0
        self.limit = limit
        self.requests = []

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        self.position = offset if whence == 0 else self.position + offset if whence == 1 else self.length + offset
        if not 0 <= self.position <= self.length:
            raise ValueError('Seek outside archive')
        return self.position

    def tell(self):
        return self.position

    def read(self, size=-1):
        if size < 0:
            size = self.length - self.position
        size = min(size, self.length - self.position)
        if size == 0:
            return b''
        if size + self.transferred > self.limit:
            raise ValueError('Explicit transfer budget exceeded')
        start, end = self.start + self.position, self.start + self.position + size - 1
        request = urllib.request.Request(URL, headers={'Range': f'bytes={start}-{end}', 'If-Match': ETAG})
        with urllib.request.urlopen(request, timeout=45) as response:
            if response.status != 206 or response.headers.get('Content-Range') != f'bytes {start}-{end}/{SIZE}' or response.headers.get('ETag') != ETAG:
                raise ValueError('Range/identity mismatch')
            data = response.read(size + 1)
        if len(data) != size:
            raise ValueError('Partial or excessive response')
        self.position += size
        self.transferred += size
        self.requests.append([start, end])
        return data

