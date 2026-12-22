"""Server-side Ed25519 cryptographic signing and verification for SkillVista certificates."""

import base64
import hashlib
import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

OFFICIAL_ISSUING_AUTHORITY = "SKILLVISTA AI \u2013 ASSESSMENT BOARD"
_DEFAULT_KEY_DIR = Path(__file__).resolve().parents[2] / "keys"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalize_issued_iso(dt: datetime | str) -> str:
    """Return deterministic UTC ISO-8601 string without microseconds for canonical hashing."""
    if isinstance(dt, str):
        parsed = datetime.fromisoformat(dt.replace("Z", "+00:00"))
    else:
        parsed = dt
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    else:
        parsed = parsed.astimezone(timezone.utc)
    return parsed.replace(microsecond=0).isoformat()


def build_credential_payload(
    *,
    certificate_id: str,
    student_id: str,
    student_name: str,
    student_email: str,
    assessment_title: str,
    skill_name: str,
    verified_score: float,
    passed_modules: str,
    issuing_authority: str,
    issued_at: datetime | str,
) -> dict[str, Any]:
    return {
        "certificate_id": str(certificate_id),
        "student_id": str(student_id),
        "student_name": str(student_name).strip(),
        "student_email": str(student_email).strip().lower(),
        "assessment_title": str(assessment_title).strip(),
        "skill_name": str(skill_name).strip(),
        "verified_score": round(float(verified_score), 1),
        "passed_modules": str(passed_modules).strip(),
        "issuing_authority": str(issuing_authority).strip(),
        "issued_at": normalize_issued_iso(issued_at),
    }


def canonical_payload_bytes(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode(
        "utf-8"
    )


def _key_directory() -> Path:
    settings = get_settings()
    if settings.CERTIFICATE_KEY_DIR.strip():
        return Path(settings.CERTIFICATE_KEY_DIR.strip())
    return _DEFAULT_KEY_DIR


@lru_cache(maxsize=1)
def _load_or_create_signing_keypair() -> tuple[Ed25519PrivateKey, Ed25519PublicKey, str, str]:
    """Load backend Ed25519 signing key from env or protected server key directory."""
    settings = get_settings()
    pem_env = (settings.CERTIFICATE_SIGNING_PRIVATE_KEY_PEM or "").strip()

    if pem_env:
        pem_bytes = pem_env.replace("\\n", "\n").encode("utf-8")
        private_key = serialization.load_pem_private_key(pem_bytes, password=None)
        if not isinstance(private_key, Ed25519PrivateKey):
            raise RuntimeError("CERTIFICATE_SIGNING_PRIVATE_KEY_PEM must be an Ed25519 private key.")
    else:
        key_dir = _key_directory()
        key_dir.mkdir(parents=True, exist_ok=True)
        priv_path = key_dir / "certificate_private_key.pem"
        pub_path = key_dir / "certificate_public_key.pem"
        if priv_path.is_file():
            private_key = serialization.load_pem_private_key(
                priv_path.read_bytes(), password=None
            )
            if not isinstance(private_key, Ed25519PrivateKey):
                raise RuntimeError("Stored certificate signing key is not an Ed25519 private key.")
        else:
            private_key = Ed25519PrivateKey.generate()
            priv_pem = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
            priv_path.write_bytes(priv_pem)
            pub_pem = private_key.public_key().public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
            pub_path.write_bytes(pub_pem)

    public_key = private_key.public_key()
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    key_id = f"SV-KEY-{sha256_bytes(public_pem.encode('utf-8'))[:12].upper()}"
    return private_key, public_key, public_pem, key_id


def get_public_key_metadata() -> dict[str, str]:
    _, _, public_pem, key_id = _load_or_create_signing_keypair()
    return {
        "algorithm": "Ed25519",
        "key_id": key_id,
        "issuing_authority": OFFICIAL_ISSUING_AUTHORITY,
        "public_key_pem": public_pem,
    }


def sign_certificate_payload(payload: dict[str, Any]) -> dict[str, str]:
    """Compute SHA-256 content hash and Ed25519 cryptographic signature on backend."""
    private_key, _, _, key_id = _load_or_create_signing_keypair()
    raw = canonical_payload_bytes(payload)
    content_hash = sha256_bytes(raw)
    sig_bytes = private_key.sign(raw)
    sig_b64 = base64.urlsafe_b64encode(sig_bytes).decode("ascii")
    return {
        "content_hash": content_hash,
        "digital_signature": sig_b64,
        "key_id": key_id,
    }


def verify_certificate_signature(
    payload: dict[str, Any],
    expected_content_hash: str,
    digital_signature: str,
) -> tuple[bool, str]:
    """Verify SHA-256 digest and Ed25519 signature against backend public key."""
    _, public_key, _, _ = _load_or_create_signing_keypair()
    raw = canonical_payload_bytes(payload)
    computed_hash = sha256_bytes(raw)
    if computed_hash != expected_content_hash:
        return False, "Credential content hash mismatch — possible tampering detected."
    try:
        sig_bytes = base64.urlsafe_b64decode(digital_signature.encode("ascii"))
        public_key.verify(sig_bytes, raw)
        return True, "Ed25519 cryptographic signature verified."
    except (InvalidSignature, ValueError):
        return False, "Digital signature verification failed — invalid or altered signature."
