"""
firebase_client.py
──────────────────
Initialises the Firebase Admin SDK once and exposes a get_db() helper
that returns the Firestore client. Call get_db() wherever you need
database access — it is safe to call multiple times (singleton pattern).
"""
import os
import logging

import firebase_admin
from firebase_admin import credentials, firestore
from django.conf import settings

logger = logging.getLogger(__name__)

_db = None


def get_db():
    """Return the initialised Firestore client (lazy singleton)."""
    global _db

    if _db is None:
        if not firebase_admin._apps:
            cred_path = settings.FIREBASE_CREDENTIALS_PATH

            if not os.path.exists(cred_path):
                raise FileNotFoundError(
                    f"Firebase credentials file not found at '{cred_path}'.\n"
                    "Steps to fix:\n"
                    "  1. Go to Firebase Console → Project Settings → Service Accounts\n"
                    "  2. Click 'Generate new private key' and save the JSON file\n"
                    "  3. Set FIREBASE_CREDENTIALS_PATH in your .env file to point to it"
                )

            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred)
            logger.info("Firebase Admin SDK initialised successfully.")

        _db = firestore.client()

    return _db
