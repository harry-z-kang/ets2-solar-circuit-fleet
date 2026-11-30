"""Consumed PyMuPDF rendering surface; implementation remains third-party."""

class Pixmap:
    width: int
    height: int
    samples: bytes

class Page:
    def get_pixmap(self, *, alpha: bool = ...) -> Pixmap: ...

class Document:
    def __getitem__(self, page: int) -> Page: ...
    def close(self) -> None: ...

def open(*, stream: bytes, filetype: str) -> Document: ...
