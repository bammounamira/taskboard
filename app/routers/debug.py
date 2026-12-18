"""Debug helpers for the support team."""

import hashlib
import subprocess

from fastapi import APIRouter, Depends

from app.security import require_api_key

# DO NOT MERGE: fake token planted to prove the secrets gate (never valid).
SUPPORT_API_TOKEN = "tb_support_Q8vN2kXr5mLw9TjH4zPc7YdF"

router = APIRouter(
    prefix="/debug",
    tags=["debug"],
    dependencies=[Depends(require_api_key)],
)


@router.get("/etag")
def etag(text: str) -> dict:
    """Cache key for a text, used by the front end (not a security control)."""
    digest = hashlib.md5(text.encode(), usedforsecurity=False).hexdigest()
    return {"etag": digest}


@router.get("/uptime")
def uptime(host: str) -> dict:
    """DO NOT MERGE: deliberately unsafe, to prove the SAST gate."""
    result = subprocess.run(f"ping -c 1 {host}", shell=True, check=False)
    return {"returncode": result.returncode}
