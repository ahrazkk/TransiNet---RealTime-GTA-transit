"""
seed_data.py
────────────
Populates Firestore with realistic sample data for the Transit
Optimization & Tracking System.

Run once before starting the server:
    python seed_data.py

What gets seeded
────────────────
  • ridership   — 90 days × 6 routes of daily ridership, delay, and on-time %
  • schedules   — full stop lists for all 6 routes
  • admins      — (optional) register a Firebase Auth user as an admin/operator

Prerequisites
─────────────
  1. Copy .env.example → .env and fill in FIREBASE_CREDENTIALS_PATH
  2. Download your Firebase service account key:
       Firebase Console → Project Settings → Service Accounts → Generate new private key
  3. Install deps:  pip install -r requirements.txt
"""
import os
import random
import sys
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv

load_dotenv()

import firebase_admin
from firebase_admin import credentials, firestore

# ─── Init Firebase ────────────────────────────────────────────────────────────

CRED_PATH = os.getenv('FIREBASE_CREDENTIALS_PATH', 'firebase_credentials.json')

if not os.path.exists(CRED_PATH):
    print(f"\n[ERROR] Firebase credentials not found at '{CRED_PATH}'.")
    print("  Download from: Firebase Console → Project Settings → Service Accounts")
    sys.exit(1)

cred = credentials.Certificate(CRED_PATH)
firebase_admin.initialize_app(cred)
db = firestore.client()

# ─── Constants ────────────────────────────────────────────────────────────────

ROUTES = [
    {'route_id': 'TRAFALGAR-North',    'route_name': 'Trafalgar Road Northbound'},
    {'route_id': 'TRAFALGAR-South',    'route_name': 'Trafalgar Road Southbound'},
    {'route_id': 'DUNDAS-East',        'route_name': 'Dundas Street Eastbound'},
    {'route_id': 'DUNDAS-West',        'route_name': 'Dundas Street Westbound'},
    {'route_id': 'HURONTARIO-Express', 'route_name': 'Hurontario LRT Express'},
    {'route_id': 'LAKESHORE-East',     'route_name': 'Lakeshore Road Eastbound'},
]

# Base ridership + noise per route (weekday numbers)
ROUTE_PROFILES = {
    'TRAFALGAR-North':    {'base': 1200, 'noise': 200},
    'TRAFALGAR-South':    {'base': 1100, 'noise': 180},
    'DUNDAS-East':        {'base':  950, 'noise': 150},
    'DUNDAS-West':        {'base':  900, 'noise': 140},
    'HURONTARIO-Express': {'base': 2100, 'noise': 300},
    'LAKESHORE-East':     {'base':  750, 'noise': 120},
}


# ─── Seed: Ridership ──────────────────────────────────────────────────────────

def seed_ridership(days: int = 90):
    """
    Write `days` × len(ROUTES) ridership documents to Firestore.
    Uses Firestore batch writes (max 500 ops / batch).
    Each document ID is  <route_id>_<YYYY-MM-DD>  for easy lookups.
    """
    print(f"\nSeeding ridership: {days} days × {len(ROUTES)} routes …")
    col       = db.collection('ridership')
    base_date = datetime.now(timezone.utc) - timedelta(days=days)

    batch  = db.batch()
    count  = 0

    for day_offset in range(days):
        date       = base_date + timedelta(days=day_offset)
        date_str   = date.strftime('%Y-%m-%d')
        is_weekend = date.weekday() >= 5

        for route in ROUTES:
            profile = ROUTE_PROFILES[route['route_id']]
            base    = profile['base']
            noise   = profile['noise']

            # Weekend ridership ~30 % lower; slow upward trend over time
            weekend_factor = 0.70 if is_weekend else 1.0
            trend          = day_offset * 1.2

            ridership    = max(0, int((base + trend + random.gauss(0, noise)) * weekend_factor))
            avg_delay    = max(0.0, round(random.gauss(3.5, 2.0), 2))
            on_time_pct  = max(0.0, min(100.0, round(random.gauss(82.0, 8.0), 1)))

            doc_id  = f"{route['route_id']}_{date_str}"
            doc_ref = col.document(doc_id)
            batch.set(doc_ref, {
                'doc_id':              doc_id,
                'route_id':            route['route_id'],
                'route_name':          route['route_name'],
                'date':                date_str,
                'ridership':           ridership,
                'avg_delay_minutes':   avg_delay,
                'on_time_percentage':  on_time_pct,
                'is_weekend':          is_weekend,
                'created_at':          datetime.now(timezone.utc).isoformat(),
            })
            count += 1

            # Commit every 490 ops (Firestore batch limit is 500)
            if count % 490 == 0:
                batch.commit()
                batch = db.batch()
                print(f"  … committed {count} records so far")

    batch.commit()
    print(f"  Done — {count} ridership records written.\n")


# ─── Seed: Schedules ──────────────────────────────────────────────────────────

def seed_schedules():
    """Write one schedule document per route to Firestore."""
    print(f"Seeding schedules for {len(ROUTES)} routes …")
    col = db.collection('schedules')

    schedules = [
        {
            'route_id':          'TRAFALGAR-North',
            'route_name':        'Trafalgar Road Northbound',
            'direction':         'Northbound',
            'frequency_minutes': 12,
            'active':            True,
            'first_departure':   '05:30',
            'last_departure':    '01:00',
            'stops': [
                {'stop_id': 'TRF-N1', 'name': 'Trafalgar & Lakeshore',   'arrival_offset_min': 0},
                {'stop_id': 'TRF-N2', 'name': 'Trafalgar & Dundas',      'arrival_offset_min': 8},
                {'stop_id': 'TRF-N3', 'name': 'Trafalgar & Hwy 5',       'arrival_offset_min': 16},
                {'stop_id': 'TRF-N4', 'name': 'Trafalgar & Britannia',   'arrival_offset_min': 24},
                {'stop_id': 'TRF-N5', 'name': 'North Oakville Terminal', 'arrival_offset_min': 32},
            ],
        },
        {
            'route_id':          'TRAFALGAR-South',
            'route_name':        'Trafalgar Road Southbound',
            'direction':         'Southbound',
            'frequency_minutes': 12,
            'active':            True,
            'first_departure':   '05:30',
            'last_departure':    '01:00',
            'stops': [
                {'stop_id': 'TRF-S1', 'name': 'North Oakville Terminal', 'arrival_offset_min': 0},
                {'stop_id': 'TRF-S2', 'name': 'Trafalgar & Britannia',   'arrival_offset_min': 8},
                {'stop_id': 'TRF-S3', 'name': 'Trafalgar & Hwy 5',       'arrival_offset_min': 16},
                {'stop_id': 'TRF-S4', 'name': 'Trafalgar & Dundas',      'arrival_offset_min': 24},
                {'stop_id': 'TRF-S5', 'name': 'Trafalgar & Lakeshore',   'arrival_offset_min': 32},
            ],
        },
        {
            'route_id':          'DUNDAS-East',
            'route_name':        'Dundas Street Eastbound',
            'direction':         'Eastbound',
            'frequency_minutes': 10,
            'active':            True,
            'first_departure':   '05:00',
            'last_departure':    '00:30',
            'stops': [
                {'stop_id': 'DUN-E1', 'name': 'Bronte GO',                  'arrival_offset_min': 0},
                {'stop_id': 'DUN-E2', 'name': 'Trafalgar & Dundas',         'arrival_offset_min': 12},
                {'stop_id': 'DUN-E3', 'name': 'Hurontario & Dundas',        'arrival_offset_min': 22},
                {'stop_id': 'DUN-E4', 'name': 'Mississauga City Centre',    'arrival_offset_min': 35},
                {'stop_id': 'DUN-E5', 'name': 'Islington Station',          'arrival_offset_min': 50},
            ],
        },
        {
            'route_id':          'DUNDAS-West',
            'route_name':        'Dundas Street Westbound',
            'direction':         'Westbound',
            'frequency_minutes': 10,
            'active':            True,
            'first_departure':   '05:00',
            'last_departure':    '00:30',
            'stops': [
                {'stop_id': 'DUN-W1', 'name': 'Islington Station',          'arrival_offset_min': 0},
                {'stop_id': 'DUN-W2', 'name': 'Mississauga City Centre',    'arrival_offset_min': 15},
                {'stop_id': 'DUN-W3', 'name': 'Hurontario & Dundas',        'arrival_offset_min': 28},
                {'stop_id': 'DUN-W4', 'name': 'Trafalgar & Dundas',         'arrival_offset_min': 38},
                {'stop_id': 'DUN-W5', 'name': 'Bronte GO',                  'arrival_offset_min': 50},
            ],
        },
        {
            'route_id':          'HURONTARIO-Express',
            'route_name':        'Hurontario LRT Express',
            'direction':         'Both',
            'frequency_minutes': 6,
            'active':            True,
            'first_departure':   '05:00',
            'last_departure':    '02:00',
            'stops': [
                {'stop_id': 'HRT-01', 'name': 'Port Credit GO',         'arrival_offset_min': 0},
                {'stop_id': 'HRT-02', 'name': 'Lakeshore & Hurontario', 'arrival_offset_min': 4},
                {'stop_id': 'HRT-03', 'name': 'Dundas & Hurontario',    'arrival_offset_min': 12},
                {'stop_id': 'HRT-04', 'name': 'City Centre Terminal',   'arrival_offset_min': 18},
                {'stop_id': 'HRT-05', 'name': 'Hwy 401 & Hurontario',   'arrival_offset_min': 25},
                {'stop_id': 'HRT-06', 'name': 'Brampton Gateway',       'arrival_offset_min': 35},
            ],
        },
        {
            'route_id':          'LAKESHORE-East',
            'route_name':        'Lakeshore Road Eastbound',
            'direction':         'Eastbound',
            'frequency_minutes': 15,
            'active':            True,
            'first_departure':   '06:00',
            'last_departure':    '23:30',
            'stops': [
                {'stop_id': 'LAK-E1', 'name': 'Bronte Harbour',   'arrival_offset_min': 0},
                {'stop_id': 'LAK-E2', 'name': 'Oakville GO',      'arrival_offset_min': 10},
                {'stop_id': 'LAK-E3', 'name': 'Port Credit GO',   'arrival_offset_min': 25},
                {'stop_id': 'LAK-E4', 'name': 'Long Branch Loop', 'arrival_offset_min': 40},
            ],
        },
    ]

    for sched in schedules:
        col.document(sched['route_id']).set({
            **sched,
            'last_updated': datetime.now(timezone.utc).isoformat(),
        })
        print(f"  Seeded schedule: {sched['route_id']}")

    print(f"  Done — {len(schedules)} schedules written.\n")


# ─── Add admin user ───────────────────────────────────────────────────────────

def add_admin_user(uid: str, email: str, role: str = 'admin'):
    """
    Register a Firebase Auth user as an admin or operator.

    Parameters
    ----------
    uid   : str   Firebase Auth UID (find it in Firebase Console → Authentication)
    email : str   User's email address (for display in audit logs)
    role  : str   'admin' or 'operator'

    Usage
    ─────
    Uncomment the call at the bottom of this file and run:
        python seed_data.py
    """
    db.collection('admins').document(uid).set({
        'uid':        uid,
        'email':      email,
        'role':       role,
        'created_at': datetime.now(timezone.utc).isoformat(),
    })
    print(f"  Admin registered: {email}  (uid={uid}, role={role})")


# ─── Entry point ──────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 60)
    print("  Transit System — Firestore Seeder")
    print("=" * 60)

    seed_ridership(days=90)
    seed_schedules()

    # ── Register a government official as admin ──────────────────────────
    # 1. Create the user in Firebase Console → Authentication (or via the
    #    frontend's sign-up flow).
    # 2. Copy their UID and paste it below, then uncomment these lines:
    #
    # add_admin_user(
    #     uid   = 'PASTE_FIREBASE_UID_HERE',
    #     email = 'official@transit.gov.ca',
    #     role  = 'admin',
    # )
    # ─────────────────────────────────────────────────────────────────────

    print("=" * 60)
    print("  All done! You can now start the Django server:")
    print("    python manage.py migrate")
    print("    python manage.py runserver")
    print("=" * 60)
