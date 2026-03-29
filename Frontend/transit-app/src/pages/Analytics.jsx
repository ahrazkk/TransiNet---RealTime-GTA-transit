import React, { useState, useEffect } from 'react';
import { Box, Typography, Grid, Card, CardContent, Chip, CircularProgress, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Paper } from '@mui/material';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { getAnalyticsOverview, getPredictions } from '../requests/requests';

function occColor(v) { return v > 0.7 ? '#EF4444' : v > 0.4 ? '#EAB308' : '#22C55E'; }

export function Analytics() {
  const [data, setData] = useState(null);
  const [preds, setPreds] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      getAnalyticsOverview(7).catch(() => null),
      getPredictions().catch(() => ({ predictions: [] })),
    ]).then(([d, p]) => {
      setData(d);
      setPreds(p.predictions || []);
      setLoading(false);
    });
  }, []);

  if (loading) return (
    <Box sx={{ display: 'flex', justifyContent: 'center', pt: 15, flexDirection: 'column', alignItems: 'center' }}>
      <CircularProgress size={32} sx={{ color: '#3B82F6' }} />
      <Typography sx={{ mt: 2, color: '#71717A', fontSize: '0.8rem', fontFamily: 'var(--mono)' }}>ANALYZING DATA...</Typography>
    </Box>
  );

  if (!data) return (
    <Box sx={{ py: 10, textAlign: 'center', color: '#71717A' }}>
      <Typography>Analytics data unavailable. Ensure backend is running.</Typography>
    </Box>
  );

  const { routes, busiest_hours } = data;
  const avgOcc = routes.length ? routes.reduce((s, r) => s + r.avg_occupancy, 0) / routes.length : 0;
  const peakHour = busiest_hours.length ? busiest_hours[0] : null;
  const hourlyChart = [...busiest_hours].sort((a, b) => a.hour - b.hour);

  // Build schedule recommendations
  const recommendations = routes
    .filter(r => r.avg_occupancy > 0.5)
    .sort((a, b) => b.avg_occupancy - a.avg_occupancy)
    .slice(0, 6)
    .map(r => {
      const currentBuses = 5;
      const needed = r.recommended_buses;
      const delta = needed - currentBuses;
      return { ...r, delta, currentBuses };
    });

  // Merge ML predictions into route data
  const predMap = {};
  preds.forEach(p => { if (!predMap[p.route_id]) predMap[p.route_id] = p; });

  return (
    <Box>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 0.5 }}>Schedule Optimization</Typography>
      <Typography sx={{ fontSize: '0.8rem', color: '#71717A', mb: 3 }}>Peak/off-peak analysis — data-driven dispatch recommendations</Typography>

      {/* Summary cards */}
      <Grid container spacing={1.5} sx={{ mb: 2 }}>
        {[
          { label: 'ROUTES ANALYZED', value: routes.length, color: '#3B82F6' },
          { label: 'AVG OCCUPANCY', value: (avgOcc * 100).toFixed(0) + '%', color: occColor(avgOcc) },
          { label: 'PEAK HOUR', value: peakHour ? `${peakHour.hour}:00` : '--', color: '#EF4444' },
          { label: 'ML PREDICTIONS', value: preds.length, color: '#A855F7' },
        ].map((s, i) => (
          <Grid item xs={6} sm={3} key={i}>
            <Card sx={{ bgcolor: '#111113' }}>
              <CardContent sx={{ p: '12px !important' }}>
                <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 0.5 }}>{s.label}</Typography>
                <Typography sx={{ fontSize: '1.25rem', fontWeight: 700, fontFamily: 'var(--mono)', color: s.color }}>{s.value}</Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      <Grid container spacing={1.5}>
        {/* Busiest Hours chart */}
        <Grid item xs={12} md={6}>
          <Card sx={{ bgcolor: '#111113' }}>
            <CardContent sx={{ p: 2 }}>
              <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>SYSTEM ACTIVITY BY HOUR</Typography>
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={hourlyChart} barSize={16}>
                  <XAxis dataKey="hour" tick={{ fontSize: 10, fill: '#71717A' }} axisLine={{ stroke: '#27272A' }} tickLine={false}
                    tickFormatter={h => `${h}:00`} />
                  <YAxis tick={{ fontSize: 10, fill: '#71717A' }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ background: '#111113', border: '1px solid #27272A', borderRadius: 2, fontSize: 12 }}
                    labelFormatter={h => `${h}:00`} />
                  <Bar dataKey="count" radius={0}>
                    {hourlyChart.map((h, i) => {
                      const max = Math.max(...hourlyChart.map(x => x.count));
                      const ratio = h.count / (max || 1);
                      return <Cell key={i} fill={ratio > 0.7 ? '#EF4444' : ratio > 0.4 ? '#EAB308' : '#22C55E'} />;
                    })}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>

        {/* Top Routes by Occupancy */}
        <Grid item xs={12} md={6}>
          <Card sx={{ bgcolor: '#111113' }}>
            <CardContent sx={{ p: 2 }}>
              <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>TOP ROUTES BY OCCUPANCY</Typography>
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={routes.slice(0, 12).sort((a, b) => b.avg_occupancy - a.avg_occupancy)} barSize={18} layout="vertical">
                  <XAxis type="number" domain={[0, 1]} tick={{ fontSize: 10, fill: '#71717A' }} axisLine={false} tickLine={false} />
                  <YAxis dataKey="route_id" type="category" tick={{ fontSize: 10, fill: '#71717A', fontFamily: 'JetBrains Mono' }}
                    axisLine={false} tickLine={false} width={40} />
                  <Tooltip contentStyle={{ background: '#111113', border: '1px solid #27272A', borderRadius: 2, fontSize: 12 }}
                    formatter={v => [(v * 100).toFixed(0) + '%', 'Occupancy']} />
                  <Bar dataKey="avg_occupancy" radius={0}>
                    {routes.slice(0, 12).sort((a, b) => b.avg_occupancy - a.avg_occupancy).map((r, i) =>
                      <Cell key={i} fill={occColor(r.avg_occupancy)} />
                    )}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>

        {/* Schedule Recommendations */}
        {recommendations.length > 0 && (
          <Grid item xs={12}>
            <Card sx={{ bgcolor: '#111113' }}>
              <CardContent sx={{ p: 2 }}>
                <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>SCHEDULE OPTIMIZATION RECOMMENDATIONS</Typography>
                <Grid container spacing={1}>
                  {recommendations.map((r, i) => (
                    <Grid item xs={12} sm={6} md={4} key={i}>
                      <Box sx={{ p: 2, border: `1px solid ${occColor(r.avg_occupancy)}30`, bgcolor: `${occColor(r.avg_occupancy)}08` }}>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                          <Typography sx={{ fontWeight: 700, fontSize: '0.9rem' }}>Route {r.route_id}</Typography>
                          <Chip label={`${(r.avg_occupancy * 100).toFixed(0)}% occ`} size="small"
                            sx={{ bgcolor: `${occColor(r.avg_occupancy)}20`, color: occColor(r.avg_occupancy), fontFamily: 'var(--mono)', fontSize: '0.7rem' }} />
                        </Box>
                        <Typography sx={{ fontSize: '0.8rem', color: '#A1A1AA', mb: 0.5 }}>
                          {r.delta > 0 ? `Needs +${r.delta} buses during peak hours` : 'Current allocation adequate'}
                        </Typography>
                        <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
                          <Typography sx={{ fontSize: '0.7rem', fontFamily: 'var(--mono)', color: '#71717A' }}>
                            {r.currentBuses} → {r.recommended_buses} buses
                          </Typography>
                          <Typography sx={{ fontSize: '0.7rem', fontFamily: 'var(--mono)', color: '#71717A' }}>
                            · {r.avg_speed_kmh} km/h avg
                          </Typography>
                        </Box>
                      </Box>
                    </Grid>
                  ))}
                </Grid>
              </CardContent>
            </Card>
          </Grid>
        )}

        {/* Route Optimization Table */}
        <Grid item xs={12}>
          <TableContainer component={Paper} sx={{ bgcolor: '#111113', border: '1px solid #27272A' }}>
            <Table size="small">
              <TableHead>
                <TableRow sx={{ '& th': { fontFamily: 'var(--mono)', fontSize: '0.6rem', color: '#71717A', letterSpacing: '0.08em', fontWeight: 500, py: 1.5 } }}>
                  <TableCell>ROUTE</TableCell>
                  <TableCell>RECORDS</TableCell>
                  <TableCell>AVG OCCUPANCY</TableCell>
                  <TableCell>AVG SPEED</TableCell>
                  <TableCell>RECOMMENDED BUSES</TableCell>
                  <TableCell>STATUS</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {routes.map((r, i) => (
                  <TableRow key={i} sx={{ bgcolor: i % 2 === 0 ? '#111113' : '#0D0D0F', '&:hover': { bgcolor: '#1A1A1F' } }}>
                    <TableCell sx={{ fontFamily: 'var(--mono)', fontSize: '0.85rem', fontWeight: 600 }}>{r.route_id}</TableCell>
                    <TableCell sx={{ fontFamily: 'var(--mono)', fontSize: '0.8rem', color: '#71717A' }}>{r.record_count.toLocaleString()}</TableCell>
                    <TableCell>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Box sx={{ width: 60, height: 4, bgcolor: '#27272A', position: 'relative' }}>
                          <Box sx={{ width: `${r.avg_occupancy * 100}%`, height: '100%', bgcolor: occColor(r.avg_occupancy), position: 'absolute' }} />
                        </Box>
                        <Typography sx={{ fontSize: '0.75rem', fontFamily: 'var(--mono)', color: occColor(r.avg_occupancy) }}>
                          {(r.avg_occupancy * 100).toFixed(0)}%
                        </Typography>
                      </Box>
                    </TableCell>
                    <TableCell sx={{ fontFamily: 'var(--mono)', fontSize: '0.8rem' }}>{r.avg_speed_kmh} km/h</TableCell>
                    <TableCell sx={{ fontFamily: 'var(--mono)', fontSize: '0.85rem', fontWeight: 600, color: '#3B82F6' }}>{r.recommended_buses}</TableCell>
                    <TableCell>
                      <Chip label={r.avg_occupancy > 0.7 ? 'Critical' : r.avg_occupancy > 0.4 ? 'Moderate' : 'Normal'} size="small"
                        sx={{ bgcolor: `${occColor(r.avg_occupancy)}15`, color: occColor(r.avg_occupancy),
                              border: `1px solid ${occColor(r.avg_occupancy)}30`, fontFamily: 'var(--mono)', fontSize: '0.7rem' }} />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Grid>
      </Grid>
    </Box>
  );
}
