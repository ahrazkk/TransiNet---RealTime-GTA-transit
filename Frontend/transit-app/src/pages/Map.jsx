import React, { useState, useCallback, useMemo, useEffect, useRef } from 'react';
import MapGL, { NavigationControl } from 'react-map-gl/maplibre';
import 'maplibre-gl/dist/maplibre-gl.css';
import DeckGL from '@deck.gl/react';
import { ScatterplotLayer, PathLayer } from '@deck.gl/layers';
import { HeatmapLayer } from '@deck.gl/aggregation-layers';
import { FlyToInterpolator } from '@deck.gl/core';
import { Box, Typography, Grid, Chip, IconButton, TextField, InputAdornment, Badge, ToggleButton, ToggleButtonGroup } from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import SearchIcon from '@mui/icons-material/Search';
import NotificationsIcon from '@mui/icons-material/Notifications';
import AltRouteIcon from '@mui/icons-material/AltRoute';
import WhatshotIcon from '@mui/icons-material/Whatshot';
import { useWebSocket, WS_STATES } from '../hooks/useWebSocket';
import { getVehicleHistory, getAllRouteShapes, getHeatmapData, getAlerts } from '../requests/requests';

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

const AGENCY_RGB = { TTC: [239, 68, 68], MiWay: [34, 197, 94], GO: [34, 211, 238], YRT: [168, 85, 247] };
const ROUTE_COLORS_RGB = [
  [59,130,246],[34,197,94],[239,68,68],[168,85,247],[234,179,8],
  [34,211,238],[249,115,22],[99,102,241],[236,72,153],[20,184,166],
];
function getRouteColorRGB(routeId) {
  let hash = 0;
  for (let i = 0; i < (routeId || '').length; i++) hash = routeId.charCodeAt(i) + ((hash << 5) - hash);
  return ROUTE_COLORS_RGB[Math.abs(hash) % ROUTE_COLORS_RGB.length];
}

const GLASS = {
  background: 'rgba(9, 9, 11, 0.55)',
  backdropFilter: 'blur(16px)',
  WebkitBackdropFilter: 'blur(16px)',
  border: '1px solid rgba(255, 255, 255, 0.07)',
};

const DARK_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';

const INITIAL_VIEW = {
  longitude: -79.38,
  latitude: 43.72,
  zoom: 11,
  pitch: 50,
  bearing: -15,
  minZoom: 9,
  maxZoom: 18,
};

export function Map({ isPreview = false }) {
  const [viewState, setViewState] = useState(isPreview ? { ...INITIAL_VIEW, pitch: 35, bearing: -10 } : INITIAL_VIEW);
  const [vehicles, setVehicles] = useState({});
  const [stats, setStats] = useState({ active: 0, overloaded: 0, agencies: new Set(), lastUpdate: null });
  const [routeFilter, setRouteFilter] = useState('');
  const [selected, setSelected] = useState(null);
  const [trail, setTrail] = useState([]);

  // Overlays
  const [overlays, setOverlays] = useState([]);
  const [routeShapes, setRouteShapes] = useState(null);
  const [heatmapData, setHeatmapData] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [showAlerts, setShowAlerts] = useState(false);
  const [nearestVehicles, setNearestVehicles] = useState(null);
  const [hoverInfo, setHoverInfo] = useState(null);

  const mapRef = useRef(null);

  // Fetch overlays
  useEffect(() => {
    if (overlays.includes('routes') && !routeShapes) {
      getAllRouteShapes().then(d => setRouteShapes(d.shapes || {})).catch(() => {});
    }
  }, [overlays, routeShapes]);

  useEffect(() => {
    if (overlays.includes('heatmap') && !heatmapData) {
      getHeatmapData(6).then(d => setHeatmapData(d.points || [])).catch(() => {});
    }
  }, [overlays, heatmapData]);

  useEffect(() => {
    if (isPreview) return;
    const fetch = () => getAlerts().then(d => setAlerts(d.alerts || [])).catch(() => {});
    fetch();
    const interval = setInterval(fetch, 30000);
    return () => clearInterval(interval);
  }, [isPreview]);

  // WebSocket
  const handleMessage = useCallback((data) => {
    if (data.type === 'live_update' && Array.isArray(data.vehicles)) {
      setVehicles(prev => {
        const next = {};
        data.vehicles.forEach(v => { if (v.vehicle_id) next[`${v.agency||'TTC'}-${v.vehicle_id}`] = v; });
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
    return arr.filter(v => v.coordinates?.latitude && v.coordinates?.longitude);
  }, [vehicles, routeFilter]);

  const handleSelectVehicle = useCallback(async (v) => {
    setSelected(v);
    setNearestVehicles(null);
    setViewState(prev => ({
      ...prev,
      longitude: v.coordinates?.longitude,
      latitude: v.coordinates?.latitude,
      zoom: 15,
      transitionDuration: 1000,
      transitionInterpolator: new FlyToInterpolator(),
    }));
    try {
      const res = await getVehicleHistory(v.vehicle_id, 60);
      const records = res.records || res || [];
      setTrail(records
        .filter(r => r.coordinates?.latitude && r.coordinates?.longitude)
        .map(r => [r.coordinates.longitude, r.coordinates.latitude])
      );
    } catch { setTrail([]); }
  }, []);

  // 3D buildings on map load
  const onMapLoad = useCallback((evt) => {
    const map = evt.target;
    mapRef.current = map;
    try {
      const layers = map.getStyle().layers || [];
      const labelLayer = layers.find(l => l.type === 'symbol' && l.layout?.['text-field']);
      const sources = map.getStyle().sources || {};
      const sourceName = Object.keys(sources).find(s => sources[s].type === 'vector');
      if (sourceName) {
        map.addLayer({
          id: '3d-buildings',
          source: sourceName,
          'source-layer': 'building',
          type: 'fill-extrusion',
          minzoom: 13,
          paint: {
            'fill-extrusion-color': '#12121a',
            'fill-extrusion-height': ['coalesce', ['get', 'render_height'], ['get', 'height'], 8],
            'fill-extrusion-base': 0,
            'fill-extrusion-opacity': 0.7,
          },
        }, labelLayer?.id);
      }
    } catch (e) {
      console.log('3D buildings not available in this tileset');
    }
  }, []);

  // Build deck.gl layers
  const deckLayers = useMemo(() => {
    const layers = [];

    // Route shape overlays
    if (overlays.includes('routes') && routeShapes) {
      const routeData = Object.entries(routeShapes).map(([rid, shape]) => ({
        path: shape.map(([lat, lng]) => [lng, lat]),
        color: getRouteColorRGB(rid),
        routeId: rid,
      }));
      layers.push(new PathLayer({
        id: 'route-shapes',
        data: routeData,
        getPath: d => d.path,
        getColor: d => [...d.color, 80],
        getWidth: 3,
        widthMinPixels: 1,
        widthMaxPixels: 4,
        pickable: false,
      }));
    }

    // Heatmap
    if (overlays.includes('heatmap') && heatmapData) {
      layers.push(new HeatmapLayer({
        id: 'heatmap',
        data: heatmapData,
        getPosition: d => [d[1], d[0]],
        getWeight: d => d[2],
        radiusPixels: 40,
        intensity: 1.5,
        threshold: 0.1,
        colorRange: [
          [255, 255, 178, 25],
          [254, 204, 92, 85],
          [253, 141, 60, 127],
          [240, 59, 32, 170],
          [189, 0, 38, 220],
        ],
      }));
    }

    // Vehicle trail
    if (trail.length > 1) {
      layers.push(new PathLayer({
        id: 'vehicle-trail',
        data: [{ path: trail }],
        getPath: d => d.path,
        getColor: [59, 130, 246, 140],
        getWidth: 3,
        widthMinPixels: 2,
        getDashArray: [6, 4],
        dashJustified: true,
        extensions: [],
      }));
    }

    // Vehicle glow (outer ring)
    layers.push(new ScatterplotLayer({
      id: 'vehicle-glow',
      data: filtered,
      getPosition: d => [d.coordinates.longitude, d.coordinates.latitude],
      getRadius: 200,
      getFillColor: d => {
        const c = AGENCY_RGB[d.agency || 'TTC'] || AGENCY_RGB.TTC;
        return [...c, 50];
      },
      radiusMinPixels: 8,
      radiusMaxPixels: 25,
      opacity: 0.5,
      pickable: false,
      updateTriggers: { getPosition: filtered.length },
    }));

    // Vehicle dots (core)
    layers.push(new ScatterplotLayer({
      id: 'vehicles',
      data: filtered,
      getPosition: d => [d.coordinates.longitude, d.coordinates.latitude],
      getRadius: 60,
      getFillColor: d => {
        const c = AGENCY_RGB[d.agency || 'TTC'] || AGENCY_RGB.TTC;
        return [...c, 220];
      },
      radiusMinPixels: 3,
      radiusMaxPixels: 10,
      opacity: 0.9,
      pickable: true,
      onClick: (info) => { if (info.object) handleSelectVehicle(info.object); },
      onHover: (info) => setHoverInfo(info.object ? info : null),
      updateTriggers: { getPosition: filtered.length },
    }));

    return layers;
  }, [filtered, trail, overlays, routeShapes, heatmapData, handleSelectVehicle]);

  // Map click for nearest vehicles
  const onMapClick = useCallback((info) => {
    if (info.layer) return; // clicked on a deck layer, handled by layer
    if (selected) return;
    const { coordinate } = info;
    if (!coordinate) return;
    const [lng, lat] = coordinate;
    const nearest = filtered
      .map(v => ({
        ...v,
        dist: Math.sqrt(Math.pow((v.coordinates.latitude - lat) * 111, 2) + Math.pow((v.coordinates.longitude - lng) * 79, 2))
      }))
      .sort((a, b) => a.dist - b.dist)
      .slice(0, 5);
    setNearestVehicles(nearest.length ? nearest : null);
  }, [filtered, selected]);

  const statusColor = status === WS_STATES.OPEN ? '#22C55E' : status === WS_STATES.CLOSED ? '#EF4444' : '#EAB308';
  const statusText = status === WS_STATES.OPEN ? 'LIVE' : status === WS_STATES.CLOSED ? 'OFFLINE' : 'CONNECTING';
  const sevColor = { high: '#EF4444', medium: '#EAB308', low: '#3B82F6' };

  return (
    <Box sx={{ height: isPreview ? '100%' : 'calc(100vh - 80px)', position: 'relative', overflow: 'hidden' }}>
      {/* DeckGL + MapLibre */}
      <DeckGL
        viewState={viewState}
        onViewStateChange={({ viewState: vs }) => setViewState(vs)}
        controller={{ doubleClickZoom: true, touchRotate: true, keyboard: true }}
        layers={deckLayers}
        onClick={onMapClick}
        getCursor={({ isDragging, isHovering }) => isDragging ? 'grabbing' : isHovering ? 'pointer' : 'grab'}
        style={{ position: 'absolute', inset: 0 }}
      >
        <MapGL
          mapStyle={DARK_STYLE}
          onLoad={onMapLoad}
          attributionControl={false}
        />
      </DeckGL>

      {/* Hover tooltip */}
      {hoverInfo && hoverInfo.object && (
        <Box sx={{
          position: 'absolute',
          left: hoverInfo.x + 12,
          top: hoverInfo.y - 12,
          ...GLASS,
          px: 1.5, py: 1,
          pointerEvents: 'none',
          zIndex: 10,
          maxWidth: 200,
        }}>
          <Typography sx={{ fontWeight: 700, fontSize: '0.8rem' }}>
            {getVehicleEmoji(hoverInfo.object.agency || 'TTC', hoverInfo.object.route_id)} {hoverInfo.object.agency || 'TTC'} {hoverInfo.object.vehicle_id}
          </Typography>
          <Typography sx={{ fontSize: '0.7rem', color: '#A1A1AA', fontFamily: 'var(--mono)' }}>
            Route {hoverInfo.object.route_id} · {(hoverInfo.object.occupancy_status || 'UNKNOWN').replace(/_/g, ' ')}
          </Typography>
        </Box>
      )}

      {!isPreview && (
        <>
          {/* Top bar: glassmorphic header */}
          <Box sx={{ position: 'absolute', top: 0, left: 0, right: 0, zIndex: 5, display: 'flex', alignItems: 'center', justifyContent: 'space-between', px: 2, py: 1.5, ...GLASS, borderTop: 'none', borderLeft: 'none', borderRight: 'none' }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <Typography sx={{ fontWeight: 700, fontSize: '1.1rem' }}>Live Tracking</Typography>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75 }}>
                <Box sx={{ width: 6, height: 6, bgcolor: statusColor, boxShadow: `0 0 8px ${statusColor}` }} />
                <Typography sx={{ fontSize: '0.65rem', color: statusColor, fontFamily: 'var(--mono)', fontWeight: 500 }}>{statusText}</Typography>
              </Box>
            </Box>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <ToggleButtonGroup size="small" value={overlays} onChange={(_, v) => setOverlays(v || [])}
                sx={{ '& .MuiToggleButton-root': { ...GLASS, color: '#71717A', fontSize: '0.6rem', px: 1.25, py: 0.3, border: '1px solid rgba(255,255,255,0.07)',
                  '&.Mui-selected': { bgcolor: 'rgba(59,130,246,0.15)', color: '#3B82F6', borderColor: 'rgba(59,130,246,0.3)' } } }}>
                <ToggleButton value="routes"><AltRouteIcon sx={{ fontSize: 13, mr: 0.5 }} />Routes</ToggleButton>
                <ToggleButton value="heatmap"><WhatshotIcon sx={{ fontSize: 13, mr: 0.5 }} />Heat</ToggleButton>
              </ToggleButtonGroup>
              <IconButton size="small" onClick={() => setShowAlerts(!showAlerts)} sx={{ color: alerts.length ? '#EF4444' : '#71717A' }}>
                <Badge badgeContent={alerts.length} color="error" max={9} sx={{ '& .MuiBadge-badge': { fontSize: '0.55rem', minWidth: 14, height: 14 } }}>
                  <NotificationsIcon sx={{ fontSize: 17 }} />
                </Badge>
              </IconButton>
              <TextField size="small" placeholder="Route..." value={routeFilter} onChange={e => setRouteFilter(e.target.value)}
                InputProps={{
                  startAdornment: <InputAdornment position="start"><SearchIcon sx={{ fontSize: 14, color: '#71717A' }} /></InputAdornment>,
                  sx: { fontSize: '0.75rem', ...GLASS, '& fieldset': { border: 'none' }, height: 30 }
                }}
                sx={{ width: 120 }}
              />
            </Box>
          </Box>

          {/* Glassmorphic stat cards — overlay on map */}
          <Box sx={{ position: 'absolute', top: 60, left: 16, zIndex: 4, display: 'flex', flexDirection: 'column', gap: 1 }}>
            {[
              { label: 'VEHICLES', value: stats.active, color: '#3B82F6' },
              { label: 'HIGH OCC.', value: stats.overloaded, color: '#EF4444' },
              { label: 'AGENCIES', value: stats.agencies.size || 0, color: '#A855F7' },
            ].map((s, i) => (
              <Box key={i} sx={{ ...GLASS, px: 1.5, py: 1, minWidth: 100 }}>
                <Typography sx={{ fontSize: '0.5rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.1em', mb: 0.25 }}>{s.label}</Typography>
                <Typography sx={{ fontSize: '1.1rem', fontWeight: 700, fontFamily: 'var(--mono)', color: s.color, textShadow: `0 0 12px ${s.color}40` }}>{s.value}</Typography>
              </Box>
            ))}
          </Box>

          {/* Bottom ticker — glassmorphic */}
          <Box sx={{ position: 'absolute', bottom: 0, left: 0, right: 0, zIndex: 5, ...GLASS, borderBottom: 'none', borderLeft: 'none', borderRight: 'none', display: 'flex', alignItems: 'center', justifyContent: 'space-between', px: 2, py: 0.6 }}>
            <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#A1A1AA' }}>
              {stats.active} vehicles · {[...stats.agencies].length} agencies · Updated {stats.lastUpdate ? `${Math.round((Date.now() - stats.lastUpdate) / 1000)}s ago` : '--'}
            </Typography>
            {alerts.length > 0 && (
              <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#EF4444', textShadow: '0 0 8px rgba(239,68,68,0.3)' }}>
                {alerts.length} alert{alerts.length !== 1 ? 's' : ''}
              </Typography>
            )}
          </Box>
        </>
      )}

      {/* Vehicle Detail Panel — glassmorphic */}
      {selected && !isPreview && (
        <Box sx={{ position: 'absolute', top: 0, right: 0, bottom: 0, width: 280, zIndex: 6, ...GLASS, borderRadius: 0, p: 2, display: 'flex', flexDirection: 'column', overflow: 'auto' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
            <Typography sx={{ fontWeight: 700, fontSize: '0.85rem' }}>Vehicle Detail</Typography>
            <IconButton size="small" onClick={() => { setSelected(null); setTrail([]); }}>
              <CloseIcon sx={{ fontSize: 16, color: '#71717A' }} />
            </IconButton>
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2, pb: 2, borderBottom: '1px solid rgba(255,255,255,0.07)' }}>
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
            <Box key={i} sx={{ display: 'flex', justifyContent: 'space-between', py: 1, borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
              <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.06em' }}>{row.label}</Typography>
              <Typography sx={{ fontSize: '0.8rem', fontFamily: 'var(--mono)', fontWeight: 500 }}>{row.value}</Typography>
            </Box>
          ))}
          {trail.length > 0 && (
            <Box sx={{ mt: 2, pt: 2, borderTop: '1px solid rgba(255,255,255,0.07)' }}>
              <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.06em', mb: 1 }}>
                TRAIL ({trail.length} points)
              </Typography>
              <Typography sx={{ fontSize: '0.7rem', color: '#A1A1AA' }}>Historical path shown as dashed blue line.</Typography>
            </Box>
          )}
        </Box>
      )}

      {/* Alerts Panel — glassmorphic */}
      {showAlerts && !isPreview && !selected && (
        <Box sx={{ position: 'absolute', top: 0, right: 0, bottom: 0, width: 280, zIndex: 6, ...GLASS, borderRadius: 0, p: 2, overflow: 'auto' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
            <Typography sx={{ fontWeight: 700, fontSize: '0.85rem' }}>Alerts ({alerts.length})</Typography>
            <IconButton size="small" onClick={() => setShowAlerts(false)}>
              <CloseIcon sx={{ fontSize: 16, color: '#71717A' }} />
            </IconButton>
          </Box>
          {alerts.length === 0 && <Typography sx={{ color: '#71717A', fontSize: '0.8rem', py: 4, textAlign: 'center' }}>No active alerts</Typography>}
          {alerts.map((a, i) => {
            const c = sevColor[a.severity] || '#71717A';
            return (
              <Box key={i} sx={{ p: 1.5, ...GLASS, bgcolor: `${c}08`, mb: 1 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                  <Box sx={{ width: 6, height: 6, bgcolor: c, boxShadow: `0 0 6px ${c}`, flexShrink: 0 }} />
                  <Typography sx={{ fontSize: '0.7rem', fontWeight: 600, lineHeight: 1.3 }}>{a.message}</Typography>
                </Box>
                <Box sx={{ display: 'flex', gap: 0.5, mt: 0.5 }}>
                  <Chip label={a.type.replace('_', ' ')} size="small" sx={{ fontSize: '0.55rem', height: 16, bgcolor: `${c}15`, color: c, fontFamily: 'var(--mono)' }} />
                  <Chip label={a.severity} size="small" sx={{ fontSize: '0.55rem', height: 16, bgcolor: `${c}15`, color: c, fontFamily: 'var(--mono)' }} />
                </Box>
              </Box>
            );
          })}
        </Box>
      )}

      {/* Nearest Vehicles Panel */}
      {nearestVehicles && !isPreview && !selected && !showAlerts && (
        <Box sx={{ position: 'absolute', top: 0, right: 0, bottom: 0, width: 280, zIndex: 6, ...GLASS, borderRadius: 0, p: 2, overflow: 'auto' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
            <Typography sx={{ fontWeight: 700, fontSize: '0.85rem' }}>Nearest Vehicles</Typography>
            <IconButton size="small" onClick={() => setNearestVehicles(null)}>
              <CloseIcon sx={{ fontSize: 16, color: '#71717A' }} />
            </IconButton>
          </Box>
          {nearestVehicles.map((v, i) => {
            const occ = (v.occupancy_status || 'UNKNOWN').replace(/_/g, ' ');
            const occC = occ.includes('FULL') || occ.includes('CRUSHED') ? '#EF4444' : occ.includes('STANDING') ? '#EAB308' : '#22C55E';
            return (
              <Box key={i} sx={{ py: 1.25, borderBottom: '1px solid rgba(255,255,255,0.05)', cursor: 'pointer', '&:hover': { bgcolor: 'rgba(255,255,255,0.03)' } }}
                onClick={() => handleSelectVehicle(v)}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Box>
                    <Typography sx={{ fontWeight: 600, fontSize: '0.8rem' }}>
                      {getVehicleEmoji(v.agency || 'TTC', v.route_id)} {v.vehicle_id}
                    </Typography>
                    <Typography sx={{ fontSize: '0.65rem', color: '#71717A', fontFamily: 'var(--mono)' }}>
                      Route {v.route_id} · {v.dist.toFixed(1)} km
                    </Typography>
                  </Box>
                  <Chip label={occ} size="small" sx={{ bgcolor: `${occC}15`, color: occC, fontSize: '0.55rem', fontFamily: 'var(--mono)', maxWidth: 90 }} />
                </Box>
              </Box>
            );
          })}
        </Box>
      )}

      {/* Navigation control — bottom right */}
      {!isPreview && (
        <Box sx={{ position: 'absolute', bottom: 40, right: 12, zIndex: 4 }}>
          <Box sx={{ ...GLASS, p: 0.5, display: 'flex', flexDirection: 'column', gap: 0.5 }}>
            <IconButton size="small" onClick={() => setViewState(v => ({ ...v, zoom: v.zoom + 1, transitionDuration: 300 }))}
              sx={{ color: '#A1A1AA', width: 28, height: 28, fontSize: '1rem' }}>+</IconButton>
            <Box sx={{ width: '100%', height: 1, bgcolor: 'rgba(255,255,255,0.07)' }} />
            <IconButton size="small" onClick={() => setViewState(v => ({ ...v, zoom: v.zoom - 1, transitionDuration: 300 }))}
              sx={{ color: '#A1A1AA', width: 28, height: 28, fontSize: '1rem' }}>−</IconButton>
          </Box>
        </Box>
      )}
    </Box>
  );
}
