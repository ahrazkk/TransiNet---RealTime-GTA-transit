import React, { useState, useEffect, useMemo } from 'react';
import { Box, Typography, Grid, Card, CardContent, Select, MenuItem, FormControl, InputLabel, CircularProgress } from '@mui/material';
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { MapContainer, TileLayer, Polyline } from 'react-leaflet';
import { getRoutes, getRouteShape, getRouteAnalytics } from '../requests/requests';

function occColor(v) { return v > 0.7 ? '#EF4444' : v > 0.4 ? '#EAB308' : '#22C55E'; }

function RouteColumn({ routeId, routes, onSelect, accent }) {
  const [shape, setShape] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!routeId) { setShape([]); setAnalytics(null); return; }
    setLoading(true);
    Promise.all([
      getRouteShape(routeId).catch(() => ({ shape: [] })),
      getRouteAnalytics(routeId, 7).catch(() => null),
    ]).then(([s, a]) => { setShape(s.shape || []); setAnalytics(a); setLoading(false); });
  }, [routeId]);

  const mapCenter = useMemo(() => {
    if (shape.length) return [shape[Math.floor(shape.length / 2)][0], shape[Math.floor(shape.length / 2)][1]];
    return [43.72, -79.38];
  }, [shape]);

  const avgOcc = useMemo(() => {
    if (!analytics?.hourly?.length) return 0;
    return analytics.hourly.reduce((s, h) => s + h.avg_occupancy, 0) / analytics.hourly.length;
  }, [analytics]);

  const avgSpeed = useMemo(() => {
    if (!analytics?.hourly?.length) return 0;
    return analytics.hourly.reduce((s, h) => s + h.avg_speed_kmh, 0) / analytics.hourly.length;
  }, [analytics]);

  return (
    <Box>
      <FormControl size="small" fullWidth sx={{ mb: 1.5 }}>
        <InputLabel sx={{ fontSize: '0.8rem' }}>Route</InputLabel>
        <Select value={routeId} label="Route" onChange={e => onSelect(e.target.value)}
          sx={{ fontSize: '0.85rem', bgcolor: '#111113', '& fieldset': { borderColor: '#27272A' } }}>
          <MenuItem value="" sx={{ fontSize: '0.85rem' }}>None</MenuItem>
          {routes.map(r => (
            <MenuItem key={r.route_id} value={r.route_id} sx={{ fontSize: '0.85rem' }}>Route {r.route_id}</MenuItem>
          ))}
        </Select>
      </FormControl>

      {!routeId && <Box sx={{ py: 8, textAlign: 'center', color: '#71717A', fontSize: '0.8rem' }}>Select a route</Box>}

      {routeId && loading && (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
          <CircularProgress size={24} sx={{ color: accent }} />
        </Box>
      )}

      {routeId && !loading && analytics && (
        <>
          {/* Mini map */}
          <Card sx={{ bgcolor: '#111113', mb: 1.5, height: 180 }}>
            <CardContent sx={{ p: 0, height: '100%', '&:last-child': { pb: 0 } }}>
              <MapContainer center={mapCenter} zoom={11} style={{ height: '100%', width: '100%' }} zoomControl={false} dragging={false} scrollWheelZoom={false}>
                <TileLayer url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png" />
                {shape.length > 1 && <Polyline positions={shape} pathOptions={{ color: accent, weight: 3, opacity: 0.8 }} />}
              </MapContainer>
            </CardContent>
          </Card>

          {/* Key metrics */}
          <Grid container spacing={1} sx={{ mb: 1.5 }}>
            {[
              { label: 'VEHICLES', value: analytics.live_vehicle_count },
              { label: 'AVG OCC', value: `${(avgOcc * 100).toFixed(0)}%` },
              { label: 'AVG SPEED', value: `${avgSpeed.toFixed(0)} km/h` },
              { label: 'PEAK', value: analytics.peak_hours?.[0] != null ? `${analytics.peak_hours[0]}:00` : '--' },
            ].map((s, i) => (
              <Grid item xs={6} key={i}>
                <Box sx={{ p: 1, border: '1px solid #27272A', bgcolor: '#0D0D0F' }}>
                  <Typography sx={{ fontSize: '0.55rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em' }}>{s.label}</Typography>
                  <Typography sx={{ fontSize: '1rem', fontWeight: 700, fontFamily: 'var(--mono)', color: accent }}>{s.value}</Typography>
                </Box>
              </Grid>
            ))}
          </Grid>

          {/* Occupancy by hour */}
          <Card sx={{ bgcolor: '#111113', mb: 1.5 }}>
            <CardContent sx={{ p: 1.5 }}>
              <Typography sx={{ fontSize: '0.55rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 1 }}>OCCUPANCY BY HOUR</Typography>
              <ResponsiveContainer width="100%" height={140}>
                <BarChart data={analytics.hourly} barSize={10}>
                  <XAxis dataKey="hour" tick={{ fontSize: 8, fill: '#71717A' }} axisLine={false} tickLine={false} tickFormatter={h => h} />
                  <YAxis domain={[0, 1]} hide />
                  <Tooltip contentStyle={{ background: '#111113', border: '1px solid #27272A', borderRadius: 2, fontSize: 11 }}
                    formatter={v => [(v * 100).toFixed(0) + '%']} labelFormatter={h => `${h}:00`} />
                  <Bar dataKey="avg_occupancy" radius={0}>
                    {analytics.hourly.map((h, i) => <Cell key={i} fill={occColor(h.avg_occupancy)} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          {/* Speed by hour */}
          <Card sx={{ bgcolor: '#111113' }}>
            <CardContent sx={{ p: 1.5 }}>
              <Typography sx={{ fontSize: '0.55rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 1 }}>SPEED BY HOUR</Typography>
              <ResponsiveContainer width="100%" height={120}>
                <LineChart data={analytics.hourly}>
                  <XAxis dataKey="hour" tick={{ fontSize: 8, fill: '#71717A' }} axisLine={false} tickLine={false} />
                  <YAxis hide />
                  <Tooltip contentStyle={{ background: '#111113', border: '1px solid #27272A', borderRadius: 2, fontSize: 11 }}
                    formatter={v => [v + ' km/h']} labelFormatter={h => `${h}:00`} />
                  <Line type="monotone" dataKey="avg_speed_kmh" stroke={accent} strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </>
      )}
    </Box>
  );
}

export function Compare() {
  const [routes, setRoutes] = useState([]);
  const [routeA, setRouteA] = useState('');
  const [routeB, setRouteB] = useState('');

  useEffect(() => { getRoutes().then(d => setRoutes(d.routes || [])).catch(() => {}); }, []);

  return (
    <Box>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 0.5 }}>Route Comparison</Typography>
      <Typography sx={{ fontSize: '0.8rem', color: '#71717A', mb: 3 }}>Side-by-side analytics for two routes</Typography>

      <Grid container spacing={2}>
        <Grid item xs={12} md={6}>
          <RouteColumn routeId={routeA} routes={routes} onSelect={setRouteA} accent="#3B82F6" />
        </Grid>
        <Grid item xs={12} md={6}>
          <RouteColumn routeId={routeB} routes={routes} onSelect={setRouteB} accent="#A855F7" />
        </Grid>
      </Grid>
    </Box>
  );
}
