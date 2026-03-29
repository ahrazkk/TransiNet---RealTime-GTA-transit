import React, { useState, useCallback, useMemo, useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import { Box, Typography, Grid, Card, CardContent, Chip, IconButton, TextField, InputAdornment } from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import SearchIcon from '@mui/icons-material/Search';
import { useWebSocket, WS_STATES } from '../hooks/useWebSocket';
import { getVehicleHistory } from '../requests/requests';

// Vehicle type emoji by agency/route
const STREETCAR_ROUTES = ['501','502','503','504','505','506','508','509','510','511','512'];
function getVehicleEmoji(agency, routeId) {
  if (agency === 'GO') return '🚆';
  if (agency === 'TTC') {
    if (STREETCAR_ROUTES.includes(routeId)) return '🚊';
    if (['1','2','3','4'].includes(routeId)) return '🚇';
    return '🚌';
  }
  return '🚌';
}

const AGENCY_COLORS = { TTC: '#EF4444', MiWay: '#22C55E', GO: '#22D3EE', YRT: '#A855F7' };

function createIcon(agency) {
  const c = AGENCY_COLORS[agency] || '#3B82F6';
  return L.divIcon({
    html: `<svg width="14" height="14"><rect width="14" height="14" fill="${c}" rx="1"/><rect x="4" y="4" width="6" height="6" fill="#09090B" rx="0"/></svg>`,
    className: '', iconSize: [14, 14], iconAnchor: [7, 7], popupAnchor: [0, -10],
  });
}
const iconCache = {};
function getIcon(a) { return iconCache[a] || (iconCache[a] = createIcon(a)); }

function FlyTo({ center }) {
  const map = useMap();
  useEffect(() => { if (center) map.flyTo(center, 14, { duration: 0.8 }); }, [center, map]);
  return null;
}

export function Map({ isPreview = false }) {
  const [vehicles, setVehicles] = useState({});
  const [stats, setStats] = useState({ active: 0, overloaded: 0, agencies: new Set(), lastUpdate: null });
  const [routeFilter, setRouteFilter] = useState('');
  const [selected, setSelected] = useState(null); // selected vehicle
  const [trail, setTrail] = useState([]);
  const [flyTarget, setFlyTarget] = useState(null);

  const handleMessage = useCallback((data) => {
    if (data.type === 'live_update' && Array.isArray(data.vehicles)) {
      setVehicles(prev => {
        const next = {};
        data.vehicles.forEach(v => { if (v.vehicle_id) next[`${v.agency||'TTC'}-${v.vehicle_id}`] = v; });
        // merge with prev for vehicles not in this batch
        Object.keys(prev).forEach(k => { if (!next[k]) next[k] = prev[k]; });
        const agencies = new Set();
        let overloaded = 0;
        Object.values(next).forEach(v => {
          agencies.add(v.agency || 'TTC');
          const o = (v.occupancy_status || '').toUpperCase();
          if (o.includes('FULL') || o.includes('STANDING') || o.includes('CRUSHED')) overloaded++;
        });
        setStats({ active: Object.keys(next).length, overloaded, agencies, lastUpdate: new Date() });
        return next;
      });
    }
  }, []);

  const { status } = useWebSocket(`ws://${window.location.host}/api/ws/live`, handleMessage);

  const filtered = useMemo(() => {
    let arr = Object.values(vehicles);
    if (routeFilter) arr = arr.filter(v => (v.route_id || '').toLowerCase().includes(routeFilter.toLowerCase()));
    return arr;
  }, [vehicles, routeFilter]);

  const handleSelectVehicle = useCallback(async (v) => {
    setSelected(v);
    setFlyTarget([v.coordinates?.latitude, v.coordinates?.longitude]);
    try {
      const res = await getVehicleHistory(v.vehicle_id, 60);
      const records = res.records || res || [];
      const pts = records
        .filter(r => r.coordinates?.latitude && r.coordinates?.longitude)
        .map(r => [r.coordinates.latitude, r.coordinates.longitude]);
      setTrail(pts);
    } catch { setTrail([]); }
  }, []);

  const statusColor = status === WS_STATES.OPEN ? '#22C55E' : status === WS_STATES.CLOSED ? '#EF4444' : '#EAB308';
  const statusText = status === WS_STATES.OPEN ? 'LIVE' : status === WS_STATES.CLOSED ? 'OFFLINE' : 'CONNECTING';

  return (
    <Box sx={{ height: isPreview ? '100%' : 'calc(100vh - 80px)', display: 'flex', flexDirection: 'column', gap: 1.5 }}>
      {!isPreview && (
        <>
          {/* Header row */}
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <Typography variant="h5" sx={{ fontWeight: 700 }}>Live Tracking</Typography>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75 }}>
                <Box sx={{ width: 6, height: 6, bgcolor: statusColor }} />
                <Typography sx={{ fontSize: '0.65rem', color: statusColor, fontFamily: 'var(--mono)', fontWeight: 500 }}>{statusText}</Typography>
              </Box>
            </Box>
            <TextField
              size="small" placeholder="Filter route..."
              value={routeFilter} onChange={e => setRouteFilter(e.target.value)}
              InputProps={{
                startAdornment: <InputAdornment position="start"><SearchIcon sx={{ fontSize: 16, color: '#71717A' }} /></InputAdornment>,
                sx: { fontSize: '0.8rem', bgcolor: '#111113', '& fieldset': { borderColor: '#27272A' } }
              }}
              sx={{ width: 180 }}
            />
          </Box>

          {/* Stats row */}
          <Grid container spacing={1.5}>
            {[
              { label: 'VEHICLES', value: stats.active, color: '#3B82F6' },
              { label: 'HIGH OCC.', value: stats.overloaded, color: '#EF4444' },
              { label: 'AGENCIES', value: stats.agencies.size || 0, color: '#A855F7' },
              { label: 'UPDATED', value: stats.lastUpdate ? stats.lastUpdate.toLocaleTimeString() : '--:--', color: '#22C55E' },
            ].map((s, i) => (
              <Grid item xs={3} key={i}>
                <Card sx={{ bgcolor: '#111113' }}>
                  <CardContent sx={{ p: '12px !important' }}>
                    <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', fontWeight: 500, letterSpacing: '0.08em', mb: 0.5 }}>{s.label}</Typography>
                    <Typography sx={{ fontSize: '1.25rem', fontWeight: 700, fontFamily: 'var(--mono)', color: s.color }}>{s.value}</Typography>
                  </CardContent>
                </Card>
              </Grid>
            ))}
          </Grid>
        </>
      )}

      {/* Map + Detail Panel */}
      <Box sx={{ flexGrow: 1, display: 'flex', gap: 0, position: 'relative' }}>
        <Box sx={{ flexGrow: 1, border: isPreview ? 'none' : '1px solid #27272A' }}>
          <MapContainer center={[43.72, -79.38]} zoom={11} style={{ height: '100%', width: '100%' }}
            zoomControl={!isPreview}>
            <TileLayer
              url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
              attribution='&copy; CARTO'
            />
            {flyTarget && <FlyTo center={flyTarget} />}
            {trail.length > 1 && <Polyline positions={trail} pathOptions={{ color: '#3B82F6', weight: 2, opacity: 0.7, dashArray: '6 4' }} />}
            {filtered.map(v => {
              const lat = v.coordinates?.latitude;
              const lng = v.coordinates?.longitude;
              if (!lat || !lng) return null;
              const a = v.agency || 'TTC';
              const key = `${a}-${v.vehicle_id}`;
              return (
                <Marker key={key} position={[lat, lng]} icon={getIcon(a)}
                  eventHandlers={{ click: () => handleSelectVehicle(v) }}>
                  <Popup>
                    <Box sx={{ fontFamily: 'Inter, sans-serif', minWidth: 140 }}>
                      <Box sx={{ fontWeight: 700, fontSize: 13, mb: 2 }}>{getVehicleEmoji(a, v.route_id)} {a} {v.vehicle_id}</Box>
                      <Box sx={{ fontSize: 12, color: '#666', lineHeight: 1.8 }}>
                        Route: <strong>{v.route_id}</strong><br/>
                        {v.occupancy_status && v.occupancy_status !== 'UNKNOWN' && <>Status: {v.occupancy_status.replace(/_/g,' ')}<br/></>}
                        {v.speed != null && <>Speed: {(v.speed * 3.6).toFixed(0)} km/h</>}
                      </Box>
                    </Box>
                  </Popup>
                </Marker>
              );
            })}
          </MapContainer>
        </Box>

        {/* Vehicle Detail Panel */}
        {selected && !isPreview && (
          <Box sx={{
            width: 280, bgcolor: '#111113', borderLeft: '1px solid #27272A',
            p: 2, display: 'flex', flexDirection: 'column', overflow: 'auto',
          }}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
              <Typography sx={{ fontWeight: 700, fontSize: '0.85rem' }}>Vehicle Detail</Typography>
              <IconButton size="small" onClick={() => { setSelected(null); setTrail([]); setFlyTarget(null); }}>
                <CloseIcon sx={{ fontSize: 16, color: '#71717A' }} />
              </IconButton>
            </Box>

            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2, pb: 2, borderBottom: '1px solid #27272A' }}>
              <Typography sx={{ fontSize: '1.5rem' }}>{getVehicleEmoji(selected.agency || 'TTC', selected.route_id)}</Typography>
              <Box>
                <Typography sx={{ fontWeight: 700, fontFamily: 'var(--mono)', fontSize: '0.9rem' }}>{selected.vehicle_id}</Typography>
                <Typography sx={{ fontSize: '0.7rem', color: '#71717A' }}>{selected.agency || 'TTC'}</Typography>
              </Box>
            </Box>

            {[
              { label: 'ROUTE', value: selected.route_id || 'N/A' },
              { label: 'OCCUPANCY', value: (selected.occupancy_status || 'UNKNOWN').replace(/_/g, ' ') },
              { label: 'SPEED', value: selected.speed != null ? `${(selected.speed * 3.6).toFixed(0)} km/h` : 'N/A' },
              { label: 'LATITUDE', value: selected.coordinates?.latitude?.toFixed(5) || 'N/A' },
              { label: 'LONGITUDE', value: selected.coordinates?.longitude?.toFixed(5) || 'N/A' },
            ].map((row, i) => (
              <Box key={i} sx={{ display: 'flex', justifyContent: 'space-between', py: 1, borderBottom: '1px solid #1E1E22' }}>
                <Typography sx={{ fontSize: '0.65rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.06em' }}>{row.label}</Typography>
                <Typography sx={{ fontSize: '0.8rem', fontFamily: 'var(--mono)', fontWeight: 500 }}>{row.value}</Typography>
              </Box>
            ))}

            {trail.length > 0 && (
              <Box sx={{ mt: 2, pt: 2, borderTop: '1px solid #27272A' }}>
                <Typography sx={{ fontSize: '0.65rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.06em', mb: 1 }}>
                  TRAIL ({trail.length} points)
                </Typography>
                <Typography sx={{ fontSize: '0.75rem', color: '#A1A1AA' }}>
                  Historical path shown on map as dashed blue line.
                </Typography>
              </Box>
            )}
          </Box>
        )}
      </Box>

      {/* Bottom ticker */}
      {!isPreview && (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, py: 0.75, px: 1, borderTop: '1px solid #27272A', bgcolor: '#111113' }}>
          <Typography sx={{ fontSize: '0.65rem', fontFamily: 'var(--mono)', color: '#71717A' }}>
            {stats.active} vehicles &nbsp;·&nbsp; {[...stats.agencies].length} agencies &nbsp;·&nbsp; Updated {stats.lastUpdate ? `${Math.round((Date.now() - stats.lastUpdate) / 1000)}s ago` : '--'}
          </Typography>
        </Box>
      )}
    </Box>
  );
}
