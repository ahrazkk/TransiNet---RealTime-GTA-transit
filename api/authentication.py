"""
authentication.py
─────────────────
Custom DRF authentication + permission classes that verify Firebase ID tokens.

Usage in views:
    authentication_classes = [FirebaseAuthentication]
    permission_classes     = [IsAuthenticated, IsFirebaseAdmin]

The frontend sends:
    Authorization: Bearer <firebase_id_token>

The token is obtained via Firebase Auth on the client (signInWithEmailAndPassword,
signInWithPopup, etc.) and should be refreshed before expiry (~1 hour).
"""
import logging

from firebase_admin import auth as firebase_auth
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission

from .firebase_client import get_db

logger = logging.getLogger(__name__)


# ─── Lightweight user wrapper ──────────────────────────────────────────────────

class FirebaseUser:
    """
    Wraps the decoded Firebase ID token so DRF's request.user works
    the same way as with Django's built-in User model.
    """
    is_anonymous = False

    def __init__(self, decoded_token: dict):
        self.uid           = decoded_token.get('uid', '')
        self.email         = decoded_token.get('email', '')
        self.decoded_token = decoded_token
        self.is_authenticated = True

    def __str__(self):
        return f"FirebaseUser(uid={self.uid}, email={self.email})"


# ─── Authentication class ──────────────────────────────────────────────────────

class FirebaseAuthentication(BaseAuthentication):
    """
    Authenticates via a Firebase ID token in the Authorization header.

        Authorization: Bearer <id_token>

    Returns (FirebaseUser, raw_token) on success, None if no token is present
    (so other authenticators can run), or raises AuthenticationFailed on a bad token.
    """

    def authenticate(self, request):
        auth_header = request.headers.get('Authorization', '')

        if not auth_header.startswith('Bearer '):
            return None  # Let DRF fall through to AllowAny / other authenticators

        raw_token = auth_header.split(' ', 1)[1].strip()
        if not raw_token:
            return None

        try:
            decoded = firebase_auth.verify_id_token(raw_token)
        except firebase_auth.ExpiredIdTokenError:
            raise AuthenticationFailed(
                'Firebase ID token has expired. Please sign in again.'
            )
        except firebase_auth.RevokedIdTokenError:
            raise AuthenticationFailed(
                'Firebase ID token has been revoked. Please sign in again.'
            )
        except firebase_auth.InvalidIdTokenError as exc:
            raise AuthenticationFailed(f'Invalid Firebase ID token: {exc}')
        except Exception as exc:
            logger.warning("Unexpected Firebase auth error: %s", exc)
            raise AuthenticationFailed(f'Authentication failed: {exc}')

        user = FirebaseUser(decoded)
        return (user, raw_token)

    def authenticate_header(self, request):
        return 'Bearer realm="transit-api"'


# ─── Permission class ──────────────────────────────────────────────────────────

class IsFirebaseAdmin(BasePermission):
    """
    Grants access only if the authenticated Firebase user has an entry in the
    Firestore 'admins' collection with role == 'admin' or 'operator'.

    To register a government official as an admin, call seed_data.add_admin_user()
    or manually create the document:
        admins/<firebase_uid>  →  { role: "admin", email: "...", ... }
    """
    message = 'You do not have the required admin/operator permissions.'

    def has_permission(self, request, view):
        user = request.user

        # Must be authenticated via Firebase first
        if not user or not getattr(user, 'is_authenticated', False):
            return False

        uid = getattr(user, 'uid', None)
        if not uid:
            return False

        try:
            db = get_db()
            admin_doc = db.collection('admins').document(uid).get()

            if not admin_doc.exists:
                logger.warning("Admin check failed — uid=%s not in 'admins' collection.", uid)
                return False

            role = admin_doc.to_dict().get('role', '')
            return role in ('admin', 'operator')

        except Exception as exc:
            logger.error("Error checking admin status for uid=%s: %s", uid, exc)
            return False
