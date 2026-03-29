import React, { useState, useEffect } from 'react';
import { Box, Typography, Grid, Card, CardContent, Chip, CircularProgress } from '@mui/material';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { getPredictions, getHealth } from '../requests/requests';

const COLORS = ['#3B82F6', '#22D3EE', '#A855F7', '#22C55E', '#EAB308', '#EF4444', '#F97316', '#6366F1'];

export function Trends() {
  const [loading, setLoading] = useState(true);
  const [preds, setPreds] = useState([]);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    Promise.all([
      getPredictions().catch(() => ({ predictions: [] })),
      getHealth().catch(() => null),
    ]).then(([p, h]) => { setPreds(p.predictions || []); setHealth(h); setLoading(false); });
  }, []);

  const chart = React.useMemo(() => {
    const m = {};
    preds.forEach(p => { if (!m[p.route_id]) m[p.route_id] = { route: p.route_id, occ: p.predicted_occupancy, buses: p.recommended_buses }; });
    return Object.values(m).slice(0, 10);
  }, [preds]);

  const latest = React.useMemo(() => {
    const seen = new Set();
    return preds.filter(p => { if (seen.has(p.route_id)) return false; seen.add(p.route_id); return true; }).slice(0, 8);
  }, [preds]);

  if (loading) return (
    <Box sx={{ display: 'flex', justifyContent: 'center', pt: 15, flexDirection: 'column', alignItems: 'center' }}>
      <CircularProgress size={32} sx={{ color: '#3B82F6' }} />
      <Typography sx={{ mt: 2, color: '#71717A', fontSize: '0.8rem', fontFamily: 'var(--mono)' }}>LOADING ML PIPELINE...</Typography>
    </Box>
  );

  return (
    <Box>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 0.5 }}>AI Predictions</Typography>
      <Typography sx={{ fontSize: '0.8rem', color: '#71717A', mb: 3 }}>Scikit-Learn RandomForest route optimization</Typography>

      <Grid container spacing={1.5}>
        {/* Chart */}
        <Grid item xs={12} md={7}>
          <Card sx={{ bgcolor: '#111113', height: '100%' }}>
            <CardContent sx={{ p: 2 }}>
              <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>PREDICTED OCCUPANCY BY ROUTE</Typography>
              {chart.length > 0 ? (
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={chart} barSize={24}>
                    <XAxis dataKey="route" tick={{ fontSize: 10, fill: '#71717A', fontFamily: 'JetBrains Mono' }} axisLine={{ stroke: '#27272A' }} tickLine={false} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 10, fill: '#71717A' }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background: '#111113', border: '1px solid #27272A', borderRadius: 2, fontSize: 12 }}
                      formatter={v => [(v * 100).toFixed(0) + '%', 'Occupancy']} />
                    <Bar dataKey="occ" radius={0}>
                      {chart.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <Box sx={{ py: 10, textAlign: 'center', color: '#71717A', fontSize: '0.8rem' }}>Awaiting prediction data...</Box>
              )}
            </CardContent>
          </Card>
        </Grid>

        {/* Dispatch */}
        <Grid item xs={12} md={5}>
          <Card sx={{ bgcolor: '#111113', height: '100%' }}>
            <CardContent sx={{ p: 2 }}>
              <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>DISPATCH RECOMMENDATIONS</Typography>
              {latest.map((p, i) => {
                const lv = p.predicted_occupancy;
                const c = lv > 0.7 ? '#EF4444' : lv > 0.4 ? '#EAB308' : '#22C55E';
                return (
                  <Box key={i} sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', py: 1.25, borderBottom: '1px solid #1E1E22' }}>
                    <Box>
                      <Typography sx={{ fontWeight: 600, fontSize: '0.85rem' }}>Route {p.route_id}</Typography>
                      <Typography sx={{ fontSize: '0.7rem', color: '#71717A', fontFamily: 'var(--mono)' }}>{(lv * 100).toFixed(0)}% predicted</Typography>
                    </Box>
                    <Chip label={`${p.recommended_buses} buses`} size="small" sx={{ bgcolor: `${c}15`, color: c, border: `1px solid ${c}30`, fontFamily: 'var(--mono)', fontSize: '0.7rem' }} />
                  </Box>
                );
              })}
              {latest.length === 0 && <Typography sx={{ py: 4, textAlign: 'center', color: '#71717A', fontSize: '0.8rem' }}>No predictions yet</Typography>}
            </CardContent>
          </Card>
        </Grid>

        {/* Health */}
        <Grid item xs={12}>
          <Card sx={{ bgcolor: '#111113' }}>
            <CardContent sx={{ p: 2 }}>
              <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>SYSTEM HEALTH</Typography>
              <Grid container spacing={1.5}>
                {health ? Object.entries(health).map(([svc, info]) => {
                  const ok = info.status === 'connected';
                  return (
                    <Grid item xs={12} sm={4} key={svc}>
                      <Box sx={{ p: 2, border: '1px solid #27272A', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Box>
                          <Typography sx={{ fontWeight: 600, fontSize: '0.85rem', textTransform: 'capitalize' }}>{svc}</Typography>
                          <Typography sx={{ fontSize: '0.7rem', color: '#71717A', fontFamily: 'var(--mono)' }}>
                            {info.live_vehicles != null && `${info.live_vehicles} vehicles`}
                            {info.predictions != null && `${info.predictions} predictions`}
                            {info.queued_messages != null && `${info.queued_messages} queued`}
                          </Typography>
                        </Box>
                        <Box sx={{ width: 8, height: 8, bgcolor: ok ? '#22C55E' : '#EF4444' }} />
                      </Box>
                    </Grid>
                  );
                }) : <Grid item xs={12}><Typography sx={{ color: '#71717A', fontSize: '0.8rem', textAlign: 'center', py: 2 }}>Health data unavailable</Typography></Grid>}
              </Grid>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}
