from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import (
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
)

out = Path("data/test.pdf")
out.parent.mkdir(parents=True, exist_ok=True)

writer = PdfWriter()
page = writer.add_blank_page(width=612, height=792)
content = (
    b"BT /F1 12 Tf 72 720 Td "
    b"(This is a sample PDF for the summary agent. Key topic: testing.) Tj ET"
)
stream = DecodedStreamObject()
stream.set_data(content)
page[NameObject("/Contents")] = stream
page[NameObject("/Resources")] = DictionaryObject(
    {
        NameObject("/Font"): DictionaryObject(
            {
                NameObject("/F1"): DictionaryObject(
                    {
                        NameObject("/Type"): NameObject("/Font"),
                        NameObject("/Subtype"): NameObject("/Type1"),
                        NameObject("/BaseFont"): NameObject("/Helvetica"),
                    }
                )
            }
        )
    }
)

with out.open("wb") as f:
    writer.write(f)

print(f"Wrote {out}")
