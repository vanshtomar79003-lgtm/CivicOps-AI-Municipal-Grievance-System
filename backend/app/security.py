import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bcrypt
from fastapi import Depends, HTTPException, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp"}

# PII detection patterns (Rule 8: never collect/store Aadhaar, PAN, banking details, passwords, OTPs)
PII_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("Aadhaar Number", re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")),
    ("PAN Number", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
    ("OTP Code", re.compile(r"(?i)\b(?:otp|one[\s-]?time[\s-]?password)\s*[:=-]?\s*\d{4,8}\b")),
    ("Bank/IFSC Detail", re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")),
    ("Password Mention", re.compile(r"(?i)\b(?:password|passcode|pin)\s*[:=-]\s*\S+")),
    ("Card Number", re.compile(r"\b(?:\d[ -]*?){13,16}\b")),
]


def detect_and_redact_pii(text: str) -> Dict[str, object]:
    """Detect sensitive personal identifiers and redact them before saving or sending to LLM."""
    if not text:
        return {"redacted_text": "", "has_pii": False, "detected_types": []}

    redacted = text
    detected: List[str] = []
    for label, pattern in PII_PATTERNS:
        if pattern.search(redacted):
            detected.append(label)
            redacted = pattern.sub(f"[REDACTED_{label.upper().replace(' ', '_').replace('/', '_')}]", redacted)

    return {
        "redacted_text": redacted,
        "has_pii": bool(detected),
        "detected_types": detected,
    }


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not credentials or not credentials.credentials:
        return None
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        user_id = payload.get("sub")
        if user_id is None:
            return None
        user = db.query(User).filter(User.id == int(user_id), User.is_active == True).first()
        return user
    except (JWTError, ValueError):
        return None


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
        )
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload.")
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )

    user = db.query(User).filter(User.id == int(user_id), User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account not found or inactive.")
    return user


def require_roles(*roles: str):
    def role_dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {', '.join(roles)}. Your role: {current_user.role}.",
            )
        return current_user

    return role_dependency


async def save_validated_image(file: UploadFile) -> str:
    """Validate uploaded image extension, MIME type, magic bytes, and size; save with UUID filename."""
    filename = Path(file.filename or "").name
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Only JPG, JPEG, PNG, and WEBP images are allowed.",
        )
    if file.content_type and file.content_type.lower() not in ALLOWED_IMAGE_MIMES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image MIME type.",
        )

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB.",
        )
    if len(content) < 16:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file appears empty or corrupt.")

    # Basic magic-byte check
    is_jpeg = content[:3] == b"\xff\xd8\xff"
    is_png = content[:8] == b"\x89PNG\r\n\x1a\n"
    is_webp = content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if not (is_jpeg or is_png or is_webp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match a valid image format (JPEG, PNG, or WEBP).",
        )

    safe_name = f"{uuid.uuid4().hex}{ext}"
    dest = settings.upload_path / safe_name
    dest.write_bytes(content)
    return safe_name
