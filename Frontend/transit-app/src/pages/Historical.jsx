import React, { useState, useEffect } from 'react';
import { Box, Typography, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Paper, Chip, TablePagination, TextField, InputAdornment, Card, CardContent } from '@mui/material';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import SearchIcon from '@mui/icons-material/Search';
import { getHistorical } from '../requests/requests';

const STREETCAR_ROUTES = ['501','502','503','504','505','506','508','509','510','511','512'];
function getEmoji(agency, route) {
  if (agency === 'GO') return '🚆';
  if (STREETCAR_ROUTES.includes(route)) return '🚊';
  if (['1','2','3','4'].includes(route)) return '🚇';
  return '🚌';
}

function occColor(occ) {
  const s = (occ || '').toUpperCase();
  if (s.includes('FULL') || s.includes('CRUSHED')) return '#EF4444';
  if (s.includes('STANDING')) return '#EAB308';
  if (s.includes('MANY') || s.includes('FEW') || s.includes('EMPTY')) return '#22C55E';
  return '#71717A';
}

export function Historical() {
  const [data, setData] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [rpp, setRpp] = useState(25);
  const [filter, setFilter] = useState('');

  const load = () => {
    const f = filter ? { route: filter } : {};
    getHistorical(f, page + 1, rpp).then(res => {
      setData(res.records || res || []);
      setTotal(res.total || 0);
    }).catch(() => {});
  };
  useEffect(load, [page, rpp, filter]);

  const chart = React.useMemo(() => {
    const m = {};
    data.forEach(r => {
      const ts = r.timestamp || r.recorded_at;
      if (!ts) return;
      const d = typeof ts === 'number' ? new Date(ts * 1000) : new Date(ts);
      const k = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      m[k] = (m[k] || 0) + 1;
    });
    return Object.entries(m).map(([t, c]) => ({ t, c })).slice(0, 20);
  }, [data]);

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Box>
          <Typography variant="h5" sx={{ fontWeight: 700 }}>Historical Logs</Typography>
          <Typography sx={{ fontSize: '0.8rem', color: '#71717A' }}>RabbitMQ → MongoDB telemetry archive</Typography>
        </Box>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Chip label={`${total.toLocaleString()} records`} size="small" sx={{ bgcolor: '#111113', color: '#3B82F6', border: '1px solid #27272A', fontFamily: 'var(--mono)' }} />
          <TextField size="small" placeholder="Route..." value={filter} onChange={e => { setFilter(e.target.value); setPage(0); }}
            InputProps={{ startAdornment: <InputAdornment position="start"><SearchIcon sx={{ fontSize: 16, color: '#71717A' }} /></InputAdornment>,
              sx: { fontSize: '0.8rem', bgcolor: '#111113', '& fieldset': { borderColor: '#27272A' } } }}
            sx={{ width: 140 }} />
        </Box>
      </Box>

      {chart.length > 0 && (
        <Card sx={{ bgcolor: '#111113', mb: 2 }}>
          <CardContent sx={{ p: '12px !important' }}>
            <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 1 }}>VOLUME</Typography>
            <ResponsiveContainer width="100%" height={100}>
              <AreaChart data={chart}>
                <XAxis dataKey="t" tick={{ fontSize: 9, fill: '#71717A' }} axisLine={false} tickLine={false} />
                <YAxis hide />
                <Tooltip contentStyle={{ background: '#111113', border: '1px solid #27272A', borderRadius: 2, fontSize: 12 }} />
                <Area type="monotone" dataKey="c" stroke="#3B82F6" fill="#3B82F610" strokeWidth={1.5} />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      <TableContainer component={Paper} sx={{ bgcolor: '#111113', border: '1px solid #27272A' }}>
        <Table size="small">
          <TableHead>
            <TableRow sx={{ '& th': { fontFamily: 'var(--mono)', fontSize: '0.6rem', color: '#71717A', letterSpacing: '0.08em', fontWeight: 500, py: 1.5 } }}>
              <TableCell>TIME</TableCell>
              <TableCell>TYPE</TableCell>
              <TableCell>VEHICLE</TableCell>
              <TableCell>AGENCY</TableCell>
              <TableCell>ROUTE</TableCell>
              <TableCell>OCCUPANCY</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {data.map((r, i) => {
              const ts = r.timestamp || r.recorded_at;
              const date = typeof ts === 'number' ? new Date(ts * 1000).toLocaleTimeString() : ts ? new Date(ts).toLocaleTimeString() : '--';
              const occ = (r.occupancy_status || 'UNKNOWN').replace(/_/g, ' ');
              return (
                <TableRow key={i} sx={{ bgcolor: i % 2 === 0 ? '#111113' : '#0D0D0F', '&:hover': { bgcolor: '#1A1A1F' } }}>
                  <TableCell sx={{ fontFamily: 'var(--mono)', fontSize: '0.75rem', color: '#71717A' }}>{date}</TableCell>
                  <TableCell sx={{ fontSize: '1rem' }}>{getEmoji(r.agency, r.route_id)}</TableCell>
                  <TableCell sx={{ fontFamily: 'var(--mono)', fontSize: '0.8rem', fontWeight: 600 }}>{r.vehicle_id}</TableCell>
                  <TableCell><Chip label={r.agency || 'TTC'} size="small" sx={{ bgcolor: `${AGENCY_COLORS[r.agency] || '#3B82F6'}15`, color: AGENCY_COLORS[r.agency] || '#3B82F6', fontSize: '0.7rem' }} /></TableCell>
                  <TableCell sx={{ fontFamily: 'var(--mono)', fontSize: '0.8rem' }}>{r.route_id}</TableCell>
                  <TableCell><Typography sx={{ fontSize: '0.75rem', color: occColor(r.occupancy_status) }}>{occ}</Typography></TableCell>
                </TableRow>
              );
            })}
            {data.length === 0 && (
              <TableRow><TableCell colSpan={6} sx={{ textAlign: 'center', py: 6, color: '#71717A' }}>Awaiting telemetry data...</TableCell></TableRow>
            )}
          </TableBody>
        </Table>
        <TablePagination component="div" count={total} page={page} rowsPerPage={rpp}
          onPageChange={(_, p) => setPage(p)} onRowsPerPageChange={e => { setRpp(+e.target.value); setPage(0); }}
          rowsPerPageOptions={[10, 25, 50, 100]}
          sx={{ borderTop: '1px solid #27272A', '& .MuiTablePagination-toolbar': { minHeight: 40 } }} />
      </TableContainer>
    </Box>
  );
}

const AGENCY_COLORS = { TTC: '#EF4444', MiWay: '#22C55E', GO: '#22D3EE', YRT: '#A855F7' };
