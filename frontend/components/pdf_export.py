"""Minimal dependency-free PDF export for sanitized RecallX postmortems."""

from __future__ import annotations

import textwrap


_REPLACEMENTS = {
    "—": "-",
    "–": "-",
    "·": " | ",
    "→": "->",
    "✓": "[x]",
    "•": "-",
    "’": "'",
    "“": '"',
    "”": '"',
}


def _pdf_text(value: str) -> str:
    """Normalize Unicode and escape PDF literal-string delimiters."""
    normalized = value
    for source, replacement in _REPLACEMENTS.items():
        normalized = normalized.replace(source, replacement)
    normalized = normalized.encode("latin-1", errors="replace").decode("latin-1")
    return normalized.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def markdown_to_pdf(markdown: str) -> bytes:
    """Render plain Markdown text into a simple, printable multi-page PDF."""
    wrapped: list[str] = []
    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        if not line:
            wrapped.append("")
            continue
        wrapped.extend(
            textwrap.wrap(
                line,
                width=100,
                break_long_words=True,
                break_on_hyphens=False,
                subsequent_indent="  ",
            ) or [""]
        )

    if not wrapped:
        wrapped = ["RecallX postmortem"]

    page_lines = [wrapped[index:index + 52] for index in range(0, len(wrapped), 52)]
    objects: dict[int, bytes] = {}
    page_ids: list[int] = []
    content_ids: list[int] = []

    objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[3] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"

    for index, lines in enumerate(page_lines):
        page_id = 4 + index * 2
        content_id = page_id + 1
        page_ids.append(page_id)
        content_ids.append(content_id)
        commands = [
            "BT",
            "/F1 9 Tf",
            "48 790 Td",
            "13 TL",
        ]
        for line in lines:
            commands.append(f"({_pdf_text(line)}) Tj")
            commands.append("T*")
        commands.append("ET")
        stream = "\n".join(commands).encode("latin-1")
        objects[content_id] = (
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream"
        )
        objects[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        ).encode("ascii")

    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    objects[2] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")

    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for object_id in range(1, max(objects) + 1):
        offsets.append(len(output))
        output.extend(f"{object_id} 0 obj\n".encode("ascii"))
        output.extend(objects[object_id])
        output.extend(b"\nendobj\n")

    xref_offset = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(output)
