"""Generate demo resumes (PDF, DOCX, TXT) into ./samples. Run: python scripts/make_samples.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sample_data import RESUMES, make_docx, make_pdf  # noqa: E402

out = pathlib.Path(__file__).resolve().parent.parent / "samples"
out.mkdir(exist_ok=True)
writers = [(".pdf", make_pdf), (".docx", make_docx), (".txt", None)]
for i, (name, text) in enumerate(RESUMES.items()):
    ext, fn = writers[i % 3]
    path = out / f"{name}{ext}"
    path.write_bytes(fn(text) if fn else text.encode())
    print("wrote", path.name)
