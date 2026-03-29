import React, { useState, useEffect } from 'react';
import { Box, Typography, Button, Grid, Container } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import { Map } from './Map';
import { getStats } from '../requests/requests';

export function Landing() {
  const nav = useNavigate();
  const [stats, setStats] = useState({});
  useEffect(() => { getStats().then(setStats).catch(() => {}); }, []);

  return (
    <Box sx={{ bgcolor: '#09090B', minHeight: '100vh' }}>
      {/* Nav */}
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', px: 4, py: 2, borderBottom: '1px solid #27272A' }}>
        <Typography sx={{ fontWeight: 700, fontSize: '0.95rem' }}>TransitNet</Typography>
        <Button size="small" onClick={() => nav('/map')} endIcon={<ArrowForwardIcon sx={{ fontSize: 14 }} />}
          sx={{ color: '#3B82F6', fontSize: '0.8rem' }}>Dashboard</Button>
      </Box>

      {/* Hero */}
      <Container maxWidth="md" sx={{ pt: 12, pb: 10, textAlign: 'center' }}>
        <Typography sx={{ fontSize: '0.7rem', fontFamily: 'var(--mono)', color: '#3B82F6', letterSpacing: '0.1em', mb: 3 }}>
          REAL-TIME TRANSIT INTELLIGENCE
        </Typography>
        <Typography sx={{ fontSize: { xs: '2rem', md: '3.2rem' }, fontWeight: 700, lineHeight: 1.1, letterSpacing: '-0.03em', mb: 3, color: '#FAFAFA' }}>
          Track every vehicle<br />across the GTA
        </Typography>
        <Typography sx={{ color: '#71717A', fontSize: '1rem', maxWidth: 460, mx: 'auto', mb: 5, lineHeight: 1.7 }}>
          Distributed microservices ingesting live GTFS-RT feeds. ML predictions via RandomForest. WebSocket broadcast to your browser.
        </Typography>
        <Box sx={{ display: 'flex', gap: 1.5, justifyContent: 'center' }}>
          <Button variant="contained" onClick={() => nav('/map')} endIcon={<ArrowForwardIcon />}
            sx={{ bgcolor: '#3B82F6', px: 3, py: 1.25, '&:hover': { bgcolor: '#2563EB' } }}>
            Open Dashboard
          </Button>
          <Button variant="outlined" onClick={() => nav('/historical')}
            sx={{ borderColor: '#27272A', color: '#A1A1AA', px: 3, py: 1.25, '&:hover': { borderColor: '#3F3F46', bgcolor: '#111113' } }}>
            View Logs
          </Button>
        </Box>
      </Container>

      {/* Stats bar */}
      <Box sx={{ borderTop: '1px solid #27272A', borderBottom: '1px solid #27272A' }}>
        <Container maxWidth="md">
          <Grid container>
            {[
              { label: 'VEHICLES', val: stats.active_vehicles || 0 },
              { label: 'ROUTES', val: stats.routes_monitored || 0 },
              { label: 'DATA POINTS', val: (stats.data_points || 0).toLocaleString() },
              { label: 'AGENCIES', val: stats.agencies || 0 },
            ].map((s, i) => (
              <Grid item xs={3} key={i} sx={{ py: 3, textAlign: 'center', borderRight: i < 3 ? '1px solid #27272A' : 'none' }}>
                <Typography sx={{ fontFamily: 'var(--mono)', fontSize: '1.5rem', fontWeight: 700, color: '#FAFAFA' }}>{s.val}</Typography>
                <Typography sx={{ fontFamily: 'var(--mono)', fontSize: '0.6rem', color: '#71717A', letterSpacing: '0.1em', mt: 0.5 }}>{s.label}</Typography>
              </Grid>
            ))}
          </Grid>
        </Container>
      </Box>

      {/* Map preview */}
      <Container maxWidth="lg" sx={{ py: 8 }}>
        <Typography sx={{ fontFamily: 'var(--mono)', fontSize: '0.65rem', color: '#71717A', letterSpacing: '0.1em', mb: 2 }}>
          LIVE FEED
        </Typography>
        <Box sx={{ height: '50vh', border: '1px solid #27272A' }}>
          <Map isPreview={true} />
        </Box>
      </Container>

      {/* Architecture */}
      <Box sx={{ borderTop: '1px solid #27272A', py: 8 }}>
        <Container maxWidth="lg">
          <Typography sx={{ fontFamily: 'var(--mono)', fontSize: '0.65rem', color: '#71717A', letterSpacing: '0.1em', mb: 3 }}>
            ARCHITECTURE
          </Typography>
          <Grid container spacing={1.5}>
            {[
              { title: 'Ingestion', desc: 'GTFS-RT feeds polled every 15s, published to RabbitMQ message queue with retry logic.' },
              { title: 'Persistence', desc: 'MongoDB for telemetry streams. PostgreSQL for ACID schedule optimization.' },
              { title: 'ML Engine', desc: 'RandomForest regressor predicts occupancy by route. Dynamic route selection via MongoDB aggregation.' },
              { title: 'Broadcast', desc: 'FastAPI WebSocket gateway polls MongoDB and pushes updates to all connected clients.' },
            ].map((f, i) => (
              <Grid item xs={12} sm={6} md={3} key={i}>
                <Box sx={{ p: 2, border: '1px solid #27272A', bgcolor: '#111113', height: '100%' }}>
                  <Typography sx={{ fontWeight: 700, fontSize: '0.85rem', mb: 1 }}>{f.title}</Typography>
                  <Typography sx={{ fontSize: '0.8rem', color: '#71717A', lineHeight: 1.6 }}>{f.desc}</Typography>
                </Box>
              </Grid>
            ))}
          </Grid>
        </Container>
      </Box>
    </Box>
  );
}
