import React, { useState, useEffect, useMemo } from 'react';
import { Box, Typography, Grid, Card, CardContent, Select, MenuItem, FormControl, InputLabel, Chip, CircularProgress } from '@mui/material';
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { MapContainer, TileLayer, Polyline, Marker, Popup } from 'react-leaflet';
import L from 'leaflet';
import { getRoutes, getRouteShape, getRouteAnalytics, getPredictions } from '../requests/requests';

const AGENCY_COLORS = { TTC: '#EF4444', MiWay: '#22C55E', GO: '#22D3EE', YRT: '#A855F7' };

function createIcon(agency) {
  const c = AGENCY_COLORS[agency] || '#3B82F6';
  return L.divIcon({
    html: `<svg width="14" height="14"><rect width="14" height="14" fill="${c}" rx="1"/><rect x="4" y="4" width="6" height="6" fill="#09090B" rx="0"/></svg>`,
    className: '', iconSize: [14, 14], iconAnchor: [7, 7],
  });
}
const iconCache = {};
function getIcon(a) { return iconCache[a] || (iconCache[a] = createIcon(a)); }

function occColor(v) { return v > 0.7 ? '#EF4444' : v > 0.4 ? '#EAB308' : '#22C55E'; }

export function RouteExplorer() {
  const [routes, setRoutes] = useState([]);
  const [selected, setSelected] = useState('');
  const [shape, setShape] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [predictions, setPredictions] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    getRoutes().then(d => setRoutes(d.routes || [])).catch(() => {});
    getPredictions().then(d => setPredictions(d.predictions || [])).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selected) return;
    setLoading(true);
    Promise.all([
      getRouteShape(selected).catch(() => ({ shape: [] })),
      getRouteAnalytics(selected, 7).catch(() => null),
    ]).then(([s, a]) => {
      setShape(s.shape || []);
      setAnalytics(a);
      setLoading(false);
    });
  }, [selected]);

  const pred = useMemo(() => predictions.find(p => p.route_id === selected), [predictions, selected]);
  const mapCenter = useMemo(() => {
    if (shape.length) return [shape[Math.floor(shape.length / 2)][0], shape[Math.floor(shape.length / 2)][1]];
    const r = routes.find(r => r.route_id === selected);
    return r?.center?.[0] ? r.center : [43.72, -79.38];
  }, [shape, selected, routes]);

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Box>
          <Typography variant="h5" sx={{ fontWeight: 700 }}>Route Explorer</Typography>
          <Typography sx={{ fontSize: '0.8rem', color: '#71717A' }}>Deep analytics per route — occupancy, speed, peak hours</Typography>
        </Box>
        <FormControl size="small" sx={{ minWidth: 180 }}>
          <InputLabel sx={{ fontSize: '0.8rem' }}>Select Route</InputLabel>
          <Select value={selected} label="Select Route" onChange={e => setSelected(e.target.value)}
            sx={{ fontSize: '0.85rem', bgcolor: '#111113', '& fieldset': { borderColor: '#27272A' } }}>
            {routes.map(r => (
              <MenuItem key={r.route_id} value={r.route_id} sx={{ fontSize: '0.85rem' }}>
                Route {r.route_id} ({r.record_count.toLocaleString()} records)
              </MenuItem>
            ))}
          </Select>
        </FormControl>
      </Box>

      {!selected && (
        <Box sx={{ py: 10, textAlign: 'center', color: '#71717A' }}>
          <Typography sx={{ fontSize: '1rem', mb: 1 }}>Select a route to explore</Typography>
          <Typography sx={{ fontSize: '0.8rem' }}>{routes.length} routes available</Typography>
        </Box>
      )}

      {selected && loading && (
        <Box sx={{ display: 'flex', justifyContent: 'center', pt: 10 }}>
          <CircularProgress size={28} sx={{ color: '#3B82F6' }} />
        </Box>
      )}

      {selected && !loading && analytics && analytics.hourly && (
        <Grid container spacing={1.5}>
          {/* Map */}
          <Grid item xs={12} md={7}>
            <Card sx={{ bgcolor: '#111113', height: 380 }}>
              <CardContent sx={{ p: 0, height: '100%', '&:last-child': { pb: 0 } }}>
                <MapContainer key={selected} center={mapCenter} zoom={12} style={{ height: '100%', width: '100%' }} zoomControl={false}>
                  <TileLayer url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png" attribution="&copy; CARTO" />
                  {shape.length > 1 && <Polyline positions={shape} pathOptions={{ color: '#3B82F6', weight: 3, opacity: 0.8 }} />}
                  {analytics.live_vehicles?.map(v => {
                    const lat = v.coordinates?.latitude, lng = v.coordinates?.longitude;
                    if (!lat || !lng) return null;
                    return (
                      <Marker key={v.vehicle_id} position={[lat, lng]} icon={getIcon(v.agency || 'TTC')}>
                        <Popup><Box sx={{ fontSize: 12 }}><strong>{v.vehicle_id}</strong><br />Occupancy: {(v.occupancy_status || 'UNKNOWN').replace(/_/g, ' ')}</Box></Popup>
                      </Marker>
                    );
                  })}
                </MapContainer>
              </CardContent>
            </Card>
          </Grid>

          {/* Stats panel */}
          <Grid item xs={12} md={5}>
            <Grid container spacing={1.5}>
              {[
                { label: 'LIVE VEHICLES', value: analytics.live_vehicle_count, color: '#3B82F6' },
                { label: 'PEAK HOUR', value: analytics.peak_hours?.[0] != null ? `${analytics.peak_hours[0]}:00` : '--', color: '#EF4444' },
                { label: 'OFF-PEAK', value: analytics.offpeak_hours?.[0] != null ? `${analytics.offpeak_hours[0]}:00` : '--', color: '#22C55E' },
                { label: 'ML BUSES', value: pred ? pred.recommended_buses : '--', color: '#A855F7' },
              ].map((s, i) => (
                <Grid item xs={6} key={i}>
                  <Card sx={{ bgcolor: '#111113' }}>
                    <CardContent sx={{ p: '12px !important' }}>
                      <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 0.5 }}>{s.label}</Typography>
                      <Typography sx={{ fontSize: '1.25rem', fontWeight: 700, fontFamily: 'var(--mono)', color: s.color }}>{s.value}</Typography>
                    </CardContent>
                  </Card>
                </Grid>
              ))}

              {/* Prediction card */}
              {pred && (
                <Grid item xs={12}>
                  <Card sx={{ bgcolor: '#111113' }}>
                    <CardContent sx={{ p: 2 }}>
                      <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 1 }}>ML PREDICTION</Typography>
                      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                        <Box>
                          <Typography sx={{ fontSize: '0.85rem', fontWeight: 600 }}>Predicted Occupancy</Typography>
                          <Typography sx={{ fontSize: '0.75rem', color: '#71717A', fontFamily: 'var(--mono)' }}>
                            Target: {pred.target_time ? new Date(pred.target_time).toLocaleTimeString() : '--'}
                          </Typography>
                        </Box>
                        <Box sx={{ textAlign: 'right' }}>
                          <Typography sx={{ fontSize: '1.5rem', fontWeight: 700, color: occColor(pred.predicted_occupancy), fontFamily: 'var(--mono)' }}>
                            {(pred.predicted_occupancy * 100).toFixed(0)}%
                          </Typography>
                          <Chip label={`${pred.recommended_buses} buses`} size="small"
                            sx={{ bgcolor: '#3B82F615', color: '#3B82F6', fontFamily: 'var(--mono)', fontSize: '0.7rem' }} />
                        </Box>
                      </Box>
                    </CardContent>
                  </Card>
                </Grid>
              )}

              {/* Live vehicles list */}
              <Grid item xs={12}>
                <Card sx={{ bgcolor: '#111113', maxHeight: 140, overflow: 'auto' }}>
                  <CardContent sx={{ p: 2 }}>
                    <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 1 }}>
                      ACTIVE VEHICLES ({analytics.live_vehicle_count})
                    </Typography>
                    {analytics.live_vehicles?.slice(0, 6).map((v, i) => (
                      <Box key={i} sx={{ display: 'flex', justifyContent: 'space-between', py: 0.5, borderBottom: '1px solid #1E1E22' }}>
                        <Typography sx={{ fontSize: '0.75rem', fontFamily: 'var(--mono)', fontWeight: 500 }}>{v.vehicle_id}</Typography>
                        <Typography sx={{ fontSize: '0.7rem', color: '#71717A' }}>{(v.occupancy_status || 'UNKNOWN').replace(/_/g, ' ')}</Typography>
                      </Box>
                    ))}
                  </CardContent>
                </Card>
              </Grid>
            </Grid>
          </Grid>

          {/* Occupancy by Hour */}
          <Grid item xs={12} md={6}>
            <Card sx={{ bgcolor: '#111113' }}>
              <CardContent sx={{ p: 2 }}>
                <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>OCCUPANCY BY HOUR</Typography>
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={analytics.hourly} barSize={16}>
                    <XAxis dataKey="hour" tick={{ fontSize: 10, fill: '#71717A' }} axisLine={{ stroke: '#27272A' }} tickLine={false}
                      tickFormatter={h => `${h}:00`} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 10, fill: '#71717A' }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background: '#111113', border: '1px solid #27272A', borderRadius: 2, fontSize: 12 }}
                      formatter={v => [(v * 100).toFixed(0) + '%', 'Occupancy']} labelFormatter={h => `${h}:00`} />
                    <Bar dataKey="avg_occupancy" radius={0}>
                      {analytics.hourly.map((h, i) => <Cell key={i} fill={occColor(h.avg_occupancy)} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </Grid>

          {/* Speed by Hour */}
          <Grid item xs={12} md={6}>
            <Card sx={{ bgcolor: '#111113' }}>
              <CardContent sx={{ p: 2 }}>
                <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>AVG SPEED BY HOUR (km/h)</Typography>
                <ResponsiveContainer width="100%" height={200}>
                  <LineChart data={analytics.hourly}>
                    <XAxis dataKey="hour" tick={{ fontSize: 10, fill: '#71717A' }} axisLine={{ stroke: '#27272A' }} tickLine={false}
                      tickFormatter={h => `${h}:00`} />
                    <YAxis tick={{ fontSize: 10, fill: '#71717A' }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background: '#111113', border: '1px solid #27272A', borderRadius: 2, fontSize: 12 }}
                      formatter={v => [v + ' km/h', 'Speed']} labelFormatter={h => `${h}:00`} />
                    <Line type="monotone" dataKey="avg_speed_kmh" stroke="#22D3EE" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </Grid>

          {/* Day of Week */}
          <Grid item xs={12}>
            <Card sx={{ bgcolor: '#111113' }}>
              <CardContent sx={{ p: 2 }}>
                <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>OCCUPANCY BY DAY OF WEEK</Typography>
                <ResponsiveContainer width="100%" height={160}>
                  <BarChart data={analytics.by_day_of_week} barSize={32}>
                    <XAxis dataKey="day" tick={{ fontSize: 10, fill: '#71717A' }} axisLine={{ stroke: '#27272A' }} tickLine={false} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 10, fill: '#71717A' }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background: '#111113', border: '1px solid #27272A', borderRadius: 2, fontSize: 12 }}
                      formatter={v => [(v * 100).toFixed(0) + '%', 'Occupancy']} />
                    <Bar dataKey="avg_occupancy" radius={0}>
                      {analytics.by_day_of_week.map((d, i) => <Cell key={i} fill={occColor(d.avg_occupancy)} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}
    </Box>
  );
}
