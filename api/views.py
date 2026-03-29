"""
views.py
────────
All six API endpoints for the Transit Optimization & Tracking System.

Public endpoints (no auth required):
    GET  /api/historical/      — raw ridership & delay records
    GET  /api/trends/          — aggregated data formatted for charts
    GET  /api/predictions/     — linear-regression forecasts
    GET  /api/schedules/       — route schedules from Firestore
    GET  /api/vehicles/        — live-simulated vehicle positions

Protected endpoint (Firebase token + admin role required):
    POST /api/adjust-schedule/ — update a route's schedule (gov. official only)
"""
import logging
from datetime import datetime, timedelta, timezone

from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import FirebaseAuthentication, IsFirebaseAdmin
from .firebase_client import get_db
from .mock_data import generate_vehicle_positions

logger = logging.getLogger(__name__)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _now_utc() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _linear_regression(x_vals: list, y_vals: list) -> tuple[float, float]:
    """
    Ordinary least-squares linear regression.
    Returns (slope, intercept) for y = slope·x + intercept.
    """
    n = len(x_vals)
    if n < 2:
        return 0.0, float(y_vals[0]) if y_vals else 0.0

    sum_x  = sum(x_vals)
    sum_y  = sum(y_vals)
    sum_xy = sum(x * y for x, y in zip(x_vals, y_vals))
    sum_x2 = sum(x * x for x in x_vals)

    denom = n * sum_x2 - sum_x ** 2
    if denom == 0:
        return 0.0, sum_y / n

    slope     = (n * sum_xy - sum_x * sum_y) / denom
    intercept = (sum_y - slope * sum_x) / n
    return slope, intercept


# ─── 1. Historical Data ───────────────────────────────────────────────────────

class HistoricalDataView(APIView):
    """
    GET /api/historical/
    Returns raw historical ridership and delay records from Firestore.

    Query params
    ────────────
    route_id  str  optional   Filter to a single route (e.g. TRAFALGAR-North)
    days      int  optional   How many days of data to return (default 30, max 365)

    Response
    ────────
    {
        "status":  "success",
        "count":   180,
        "filters": { "route_id": null, "days": 30 },
        "data": [
            {
                "route_id":           "HURONTARIO-Express",
                "route_name":         "Hurontario LRT Express",
                "date":               "2026-03-27",
                "ridership":          2341,
                "avg_delay_minutes":  3.8,
                "on_time_percentage": 84.2,
                "is_weekend":         false
            },
            ...
        ]
    }
    """
    authentication_classes = []
    permission_classes     = [AllowAny]

    def get(self, request):
        route_id = request.query_params.get('route_id')

        try:
            days = int(request.query_params.get('days', 30))
            days = max(1, min(days, 365))
        except ValueError:
            return Response(
                {'status': 'error', 'message': "'days' must be an integer."},
                status=400,
            )

        try:
            db  = get_db()
            col = db.collection('ridership')

            if route_id:
                query = (
                    col
                    .where('route_id', '==', route_id)
                    .order_by('date', direction='DESCENDING')
                    .limit(days)
                )
            else:
                # Up to days × 6 routes worth of records
                query = (
                    col
                    .order_by('date', direction='DESCENDING')
                    .limit(days * 6)
                )

            data = [doc.to_dict() for doc in query.stream()]

            # Drop internal Firestore fields before returning
            for rec in data:
                rec.pop('created_at', None)
                rec.pop('doc_id', None)

            return Response({
                'status':  'success',
                'count':   len(data),
                'filters': {'route_id': route_id, 'days': days},
                'data':    data,
            })

        except Exception as exc:
            logger.exception("HistoricalDataView error")
            return Response({'status': 'error', 'message': str(exc)}, status=500)


# ─── 2. Trends (aggregated for charts) ────────────────────────────────────────

class TrendsView(APIView):
    """
    GET /api/trends/
    Returns historical data grouped by day / week / month, ready for
    the Data Trends & Analysis page chart components.

    Query params
    ────────────
    route_id  str   optional   Filter to a single route
    group_by  str   optional   'day' | 'week' | 'month'  (default 'week')

    Response
    ────────
    {
        "status":   "success",
        "group_by": "week",
        "data": [
            {
                "period":                   "2026-W10",
                "total_ridership":          14200,
                "avg_ridership_per_record": 2033.0,
                "avg_delay_minutes":        3.6,
                "avg_on_time_percentage":   83.1,
                "data_points":              7
            },
            ...
        ]
    }
    """
    authentication_classes = []
    permission_classes     = [AllowAny]

    def get(self, request):
        route_id = request.query_params.get('route_id')
        group_by = request.query_params.get('group_by', 'week')

        if group_by not in ('day', 'week', 'month'):
            return Response(
                {'status': 'error', 'message': "group_by must be 'day', 'week', or 'month'."},
                status=400,
            )

        try:
            db  = get_db()
            col = db.collection('ridership')

            query = col.order_by('date')
            if route_id:
                query = col.where('route_id', '==', route_id).order_by('date')

            records = [doc.to_dict() for doc in query.stream()]

            # ── Aggregate ──────────────────────────────────────────────────
            buckets: dict[str, dict] = {}

            for rec in records:
                try:
                    date = datetime.strptime(rec['date'], '%Y-%m-%d')
                except (ValueError, KeyError):
                    continue

                if group_by == 'week':
                    iso  = date.isocalendar()
                    key  = f"{iso[0]}-W{iso[1]:02d}"
                elif group_by == 'month':
                    key  = date.strftime('%Y-%m')
                else:
                    key  = rec['date']

                if key not in buckets:
                    buckets[key] = {
                        'period':          key,
                        'total_ridership': 0,
                        'delay_sum':       0.0,
                        'on_time_sum':     0.0,
                        'count':           0,
                    }

                b = buckets[key]
                b['total_ridership'] += rec.get('ridership', 0)
                b['delay_sum']       += rec.get('avg_delay_minutes', 0)
                b['on_time_sum']     += rec.get('on_time_percentage', 0)
                b['count']           += 1

            # ── Format output ──────────────────────────────────────────────
            result = []
            for key in sorted(buckets):
                b = buckets[key]
                c = b['count']
                result.append({
                    'period':                   b['period'],
                    'total_ridership':          b['total_ridership'],
                    'avg_ridership_per_record': round(b['total_ridership'] / c, 1) if c else 0,
                    'avg_delay_minutes':        round(b['delay_sum'] / c, 2)       if c else 0,
                    'avg_on_time_percentage':   round(b['on_time_sum'] / c, 1)     if c else 0,
                    'data_points':              c,
                })

            return Response({
                'status':       'success',
                'group_by':     group_by,
                'route_filter': route_id,
                'periods':      len(result),
                'data':         result,
            })

        except Exception as exc:
            logger.exception("TrendsView error")
            return Response({'status': 'error', 'message': str(exc)}, status=500)


# ─── 3. Predictions ───────────────────────────────────────────────────────────

class PredictionsView(APIView):
    """
    GET /api/predictions/
    Runs a simple linear regression over the last 60 days of ridership data
    and projects ridership + average delay forward by `horizon_days` days.

    Query params
    ────────────
    route_id      str  optional   Filter to a single route
    horizon_days  int  optional   Days ahead to forecast (default 7, max 30)

    Response
    ────────
    {
        "status":           "success",
        "model":            "linear_regression",
        "training_records": 60,
        "horizon_days":     7,
        "baselines": {
            "avg_daily_ridership": 2033,
            "avg_delay_minutes":   3.6
        },
        "trend": {
            "ridership_slope_per_day": 1.2,
            "delay_slope_per_day":     0.005
        },
        "predictions": [
            {
                "date":                       "2026-03-29",
                "predicted_ridership":        2150,
                "predicted_avg_delay_minutes": 3.8,
                "confidence":                 "medium"
            },
            ...
        ]
    }
    """
    authentication_classes = []
    permission_classes     = [AllowAny]

    def get(self, request):
        route_id = request.query_params.get('route_id')

        try:
            horizon_days = int(request.query_params.get('horizon_days', 7))
            horizon_days = max(1, min(horizon_days, 30))
        except ValueError:
            return Response(
                {'status': 'error', 'message': "'horizon_days' must be an integer."},
                status=400,
            )

        try:
            db  = get_db()
            col = db.collection('ridership')

            if route_id:
                query = (
                    col
                    .where('route_id', '==', route_id)
                    .order_by('date')
                    .limit(60)
                )
            else:
                query = col.order_by('date').limit(60)

            records = [doc.to_dict() for doc in query.stream()]

            if len(records) < 3:
                return Response(
                    {
                        'status':  'error',
                        'message': (
                            'Not enough historical data to generate predictions. '
                            'Run seed_data.py first to populate Firestore.'
                        ),
                    },
                    status=422,
                )

            # ── Build regression inputs ────────────────────────────────────
            records.sort(key=lambda r: r.get('date', ''))
            base_date = datetime.strptime(records[0]['date'], '%Y-%m-%d')

            x_vals, ridership_vals, delay_vals = [], [], []
            for rec in records:
                try:
                    d = datetime.strptime(rec['date'], '%Y-%m-%d')
                    x_vals.append((d - base_date).days)
                    ridership_vals.append(float(rec.get('ridership', 0)))
                    delay_vals.append(float(rec.get('avg_delay_minutes', 0)))
                except (ValueError, KeyError):
                    continue

            r_slope, r_intercept = _linear_regression(x_vals, ridership_vals)
            d_slope, d_intercept = _linear_regression(x_vals, delay_vals)

            # ── Project forward ────────────────────────────────────────────
            last_date = datetime.strptime(records[-1]['date'], '%Y-%m-%d')
            last_x    = (last_date - base_date).days

            confidence = 'high' if len(x_vals) >= 30 else ('medium' if len(x_vals) >= 14 else 'low')

            predictions = []
            for i in range(1, horizon_days + 1):
                fx          = last_x + i
                future_date = last_date + timedelta(days=i)
                predictions.append({
                    'date':                        future_date.strftime('%Y-%m-%d'),
                    'predicted_ridership':         max(0, round(r_slope * fx + r_intercept)),
                    'predicted_avg_delay_minutes': max(0.0, round(d_slope * fx + d_intercept, 2)),
                    'confidence':                  confidence,
                })

            avg_ridership = sum(ridership_vals) / len(ridership_vals)
            avg_delay     = sum(delay_vals)     / len(delay_vals)

            return Response({
                'status':           'success',
                'route_filter':     route_id,
                'model':            'linear_regression',
                'training_records': len(x_vals),
                'horizon_days':     horizon_days,
                'baselines': {
                    'avg_daily_ridership': round(avg_ridership),
                    'avg_delay_minutes':   round(avg_delay, 2),
                },
                'trend': {
                    'ridership_slope_per_day': round(r_slope, 2),
                    'delay_slope_per_day':     round(d_slope, 4),
                },
                'predictions': predictions,
            })

        except Exception as exc:
            logger.exception("PredictionsView error")
            return Response({'status': 'error', 'message': str(exc)}, status=500)


# ─── 4. Schedules ─────────────────────────────────────────────────────────────

class SchedulesView(APIView):
    """
    GET /api/schedules/
    Returns all active route schedules stored in Firestore.

    Query params
    ────────────
    route_id  str  optional   Return only the specified route's schedule

    Response (all routes)
    ─────────────────────
    {
        "status": "success",
        "count":  6,
        "data": [
            {
                "route_id":          "HURONTARIO-Express",
                "route_name":        "Hurontario LRT Express",
                "direction":         "Both",
                "frequency_minutes": 6,
                "first_departure":   "05:00",
                "last_departure":    "02:00",
                "active":            true,
                "stops": [
                    { "stop_id": "HRT-01", "name": "Port Credit GO", "arrival_offset_min": 0 },
                    ...
                ]
            },
            ...
        ]
    }
    """
    authentication_classes = []
    permission_classes     = [AllowAny]

    def get(self, request):
        route_id = request.query_params.get('route_id')

        try:
            db  = get_db()
            col = db.collection('schedules')

            if route_id:
                doc = col.document(route_id).get()
                if not doc.exists:
                    return Response(
                        {'status': 'error', 'message': f"Route '{route_id}' not found."},
                        status=404,
                    )
                data = doc.to_dict()
                data.pop('last_updated', None)
                return Response({'status': 'success', 'data': data})

            docs = list(col.where('active', '==', True).stream())
            data = []
            for doc in docs:
                rec = doc.to_dict()
                rec.pop('last_updated', None)
                data.append(rec)

            return Response({'status': 'success', 'count': len(data), 'data': data})

        except Exception as exc:
            logger.exception("SchedulesView error")
            return Response({'status': 'error', 'message': str(exc)}, status=500)


# ─── 5. Vehicles (IoT-simulated) ──────────────────────────────────────────────

class VehiclesView(APIView):
    """
    GET /api/vehicles/
    Returns a fresh snapshot of all active vehicle positions.
    Positions are IoT-simulated on each request (see mock_data.py) matching
    the vehicle node schema defined in the interim report.

    Query params
    ────────────
    route_id  str  optional   Filter to vehicles on a specific route

    Response
    ────────
    {
        "status":       "success",
        "count":        24,
        "generated_at": "2026-03-28T12:00:00Z",
        "vehicles": [
            {
                "vehicle_id":      "BUS-101",
                "route_id":        "TRAFALGAR-North",
                "route_name":      "Trafalgar Road Northbound",
                "timestamp":       "2026-03-28T12:00:00Z",
                "coordinates":     { "latitude": 43.512345, "longitude": -79.692345 },
                "heading_degrees": 12,
                "speed_kmh":       42,
                "status":          "In_Transit",
                "delay_minutes":   0,
                "passenger_count": 37,
                "occupancy":       "Medium",
                "next_stop":       "Stop 14"
            },
            ...
        ]
    }
    """
    authentication_classes = []
    permission_classes     = [AllowAny]

    def get(self, request):
        route_id = request.query_params.get('route_id')

        try:
            vehicles = generate_vehicle_positions()

            if route_id:
                vehicles = [v for v in vehicles if v['route_id'] == route_id]

            return Response({
                'status':       'success',
                'count':        len(vehicles),
                'generated_at': _now_utc(),
                'route_filter': route_id,
                'vehicles':     vehicles,
            })

        except Exception as exc:
            logger.exception("VehiclesView error")
            return Response({'status': 'error', 'message': str(exc)}, status=500)


# ─── 6. Adjust Schedule (admin-only POST) ─────────────────────────────────────

class AdjustScheduleView(APIView):
    """
    POST /api/adjust-schedule/
    Allows a government official (admin/operator role) to update a route's
    schedule in Firestore. Every change is written to a 'schedule_audit_log'
    collection for traceability.

    Auth
    ────
    Requires: Authorization: Bearer <firebase_id_token>
    The UID must exist in Firestore's 'admins' collection with role 'admin'
    or 'operator'. Use seed_data.add_admin_user() to register officials.

    Request body (JSON)
    ───────────────────
    {
        "route_id":          "TRAFALGAR-North",   ← required
        "frequency_minutes": 8,                   ← optional
        "active":            true,                ← optional
        "stops": [...],                           ← optional (full replacement)
        "note":  "Peak-hour frequency increase"   ← optional, logged in audit trail
    }

    Response (200 OK)
    ─────────────────
    {
        "status":  "success",
        "message": "Schedule for route 'TRAFALGAR-North' updated successfully.",
        "updated_schedule": { ... }
    }
    """
    authentication_classes = [FirebaseAuthentication]
    permission_classes     = [IsAuthenticated, IsFirebaseAdmin]

    # Fields that callers are allowed to update
    _ALLOWED_FIELDS = frozenset({
        'frequency_minutes',
        'stops',
        'active',
        'note',
        'route_name',
        'first_departure',
        'last_departure',
    })

    def post(self, request):
        body     = request.data
        route_id = body.get('route_id')

        if not route_id:
            return Response(
                {'status': 'error', 'message': "'route_id' is required."},
                status=400,
            )

        # ── Build the update payload ───────────────────────────────────────
        changes = {
            field: body[field]
            for field in self._ALLOWED_FIELDS
            if field in body
        }

        if not changes:
            return Response(
                {'status': 'error', 'message': 'No updatable fields provided.'},
                status=400,
            )

        # Validate types for critical fields
        if 'frequency_minutes' in changes:
            try:
                changes['frequency_minutes'] = int(changes['frequency_minutes'])
                if changes['frequency_minutes'] < 1:
                    raise ValueError
            except (ValueError, TypeError):
                return Response(
                    {'status': 'error', 'message': "'frequency_minutes' must be a positive integer."},
                    status=400,
                )

        if 'active' in changes and not isinstance(changes['active'], bool):
            return Response(
                {'status': 'error', 'message': "'active' must be a boolean."},
                status=400,
            )

        # ── Persist to Firestore ───────────────────────────────────────────
        try:
            db  = get_db()
            ref = db.collection('schedules').document(route_id)

            if not ref.get().exists:
                return Response(
                    {'status': 'error', 'message': f"Route '{route_id}' not found."},
                    status=404,
                )

            now = _now_utc()
            ref.update({
                **changes,
                'last_updated': now,
                'updated_by':   request.user.email,
            })

            # Audit log
            db.collection('schedule_audit_log').add({
                'route_id':   route_id,
                'updated_by': request.user.email,
                'uid':        request.user.uid,
                'timestamp':  now,
                'changes':    changes,
            })

            updated = ref.get().to_dict()
            updated.pop('last_updated', None)

            return Response({
                'status':           'success',
                'message':          f"Schedule for route '{route_id}' updated successfully.",
                'updated_schedule': updated,
            })

        except Exception as exc:
            logger.exception("AdjustScheduleView error")
            return Response({'status': 'error', 'message': str(exc)}, status=500)
