import time

import bcrypt
import jwt
import pytest

from common import http
from common.parsing import ParseError, extract_text
from sample_data import RESUMES, make_docx, make_pdf


def test_txt_docx_and_pdf_are_parsed():
    text = RESUMES["rahul_verma"]
    for name, data in (("a.txt", text.encode()), ("a.docx", make_docx(text)), ("a.pdf", make_pdf(text))):
        out = extract_text(data, name)
        assert "Rahul Verma" in out and "React" in out, name


def test_invalid_files_raise_parse_error():
    with pytest.raises(ParseError):
        extract_text(b"not a zip", "x.docx")
    with pytest.raises(ParseError):
        extract_text(b"%PDF-garbage", "x.pdf")
    with pytest.raises(ParseError):
        extract_text(b"hi", "x.txt")  # too short to be a resume
    with pytest.raises(ParseError):
        extract_text(b"x" * 100, "x.exe")


def test_bcrypt_hash_verifies_and_rejects():
    h = bcrypt.hashpw(b"Passw0rd!", bcrypt.gensalt(rounds=4))
    assert bcrypt.checkpw(b"Passw0rd!", h) and not bcrypt.checkpw(b"wrong", h)


def _event(token):
    return {"headers": {"authorization": f"Bearer {token}"}}


def test_jwt_roundtrip(monkeypatch):
    token = http.issue_token("u1", "a@b.co", "Ann")
    assert http.current_user(_event(token))["uid"] == "u1"


def test_jwt_rejects_tampered_expired_and_missing(monkeypatch):
    good = http.issue_token("u1", "a@b.co", "Ann")
    with pytest.raises(http.ApiError) as e:
        http.current_user(_event(good[:-3] + "abc"))
    assert e.value.status == 401
    expired = jwt.encode({"sub": "u1", "exp": int(time.time()) - 10}, "x" * 48, algorithm="HS256")
    with pytest.raises(http.ApiError) as e:
        http.current_user(_event(expired))
    assert "expired" in e.value.message.lower()
    none_alg = jwt.encode({"sub": "u1", "exp": int(time.time()) + 100}, "", algorithm="none")
    with pytest.raises(http.ApiError):
        http.current_user(_event(none_alg))
    with pytest.raises(http.ApiError):
        http.current_user({"headers": {}})


def test_short_secret_is_refused(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "short")
    with pytest.raises(RuntimeError):
        http.issue_token("u", "e", "n")
