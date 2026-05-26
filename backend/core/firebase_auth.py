"""Firebase Authentication — verify ID tokens from the web client."""

from __future__ import annotations

import json
import os
from typing import Any

_firebase_app = None


def firebase_enabled() -> bool:
    return bool(os.getenv("AISEC_FIREBASE_PROJECT_ID", "").strip())


def _init_firebase() -> None:
    global _firebase_app
    if _firebase_app is not None:
        return
    import firebase_admin
    from firebase_admin import credentials

    project_id = os.environ["AISEC_FIREBASE_PROJECT_ID"].strip()
    cred = None
    cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
    cred_json = os.getenv("AISEC_FIREBASE_CREDENTIALS_JSON", "").strip()

    if cred_path and os.path.isfile(cred_path):
        cred = credentials.Certificate(cred_path)
    elif cred_json:
        cred = credentials.Certificate(json.loads(cred_json))

    if cred:
        _firebase_app = firebase_admin.initialize_app(cred, {"projectId": project_id})
    else:
        # GCP / Cloud Run: application default credentials
        _firebase_app = firebase_admin.initialize_app(
            options={"projectId": project_id}
        )


def verify_id_token(token: str) -> dict[str, Any]:
    """Returns decoded Firebase claims (uid, email, …)."""
    if not firebase_enabled():
        raise RuntimeError("Firebase is not configured")
    _init_firebase()
    from firebase_admin import auth

    return auth.verify_id_token(token)
