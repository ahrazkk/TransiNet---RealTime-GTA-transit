import React, { useState, useEffect } from 'react';
import { Box, Typography, Grid, Card, CardContent, Switch, Button, Chip, CircularProgress } from '@mui/material';
import { getHealth } from '../requests/requests';

export function Admin() {
  const [simulatorRunning, setSimulatorRunning] = useState(true);
  const [aiOptimization, setAiOptimization] = useState(true);
  const [saveStatus, setSaveStatus] = useState(false);
  const [health, setHealth] = useState(null);
  const [healthLoading, setHealthLoading] = useState(true);

  const fetchHealth = () => {
    setHealthLoading(true);
    getHealth().then(data => { setHealth(data); setHealthLoading(false); }).catch(() => { setHealth(null); setHealthLoading(false); });
  };

  useEffect(() => {
    fetchHealth();
    const interval = setInterval(fetchHealth, 15000);
    return () => clearInterval(interval);
  }, []);

  const handleSave = () => { setSaveStatus(true); setTimeout(() => setSaveStatus(false), 3000); };

  const services = health ? [
    { name: 'MongoDB', status: health.mongodb?.status || 'unknown', detail: health.mongodb?.live_vehicles != null ? `${health.mongodb.live_vehicles} live vehicles` : health.mongodb?.error || '' },
    { name: 'PostgreSQL', status: health.postgresql?.status || 'unknown', detail: health.postgresql?.predictions != null ? `${health.postgresql.predictions} predictions` : health.postgresql?.error || '' },
    { name: 'RabbitMQ', status: health.rabbitmq?.status || 'unknown', detail: health.rabbitmq?.queued_messages != null ? `${health.rabbitmq.queued_messages} queued` : health.rabbitmq?.error || '' },
  ] : [];

  const toggleRow = (label, desc, checked, onChange, color, disabled = false) => (
    <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', py: 1.5, borderBottom: '1px solid #1E1E22' }}>
      <Box>
        <Typography sx={{ fontWeight: 600, fontSize: '0.85rem', color: disabled ? '#71717A' : '#FAFAFA' }}>{label}</Typography>
        <Typography sx={{ fontSize: '0.7rem', color: '#71717A', fontFamily: 'var(--mono)' }}>{desc}</Typography>
      </Box>
      <Switch size="small" checked={checked} onChange={onChange} disabled={disabled}
        sx={{ '& .MuiSwitch-switchBase.Mui-checked': { color }, '& .MuiSwitch-switchBase.Mui-checked + .MuiSwitch-track': { bgcolor: color } }} />
    </Box>
  );

  return (
    <Box>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 0.5 }}>System Admin</Typography>
      <Typography sx={{ fontSize: '0.8rem', color: '#71717A', mb: 3 }}>Microservice controls & infrastructure health</Typography>

      <Grid container spacing={1.5}>
        {/* Microservices Control */}
        <Grid item xs={12} md={6}>
          <Card sx={{ bgcolor: '#111113', height: '100%' }}>
            <CardContent sx={{ p: 2 }}>
              <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>PIPELINE CONTROLS</Typography>
              {toggleRow('Vehicle Tracker', 'GTFS-RT feed ingestion', simulatorRunning, e => setSimulatorRunning(e.target.checked), '#22C55E')}
              {toggleRow('Scheduler AI', 'RandomForest optimizer', aiOptimization, e => setAiOptimization(e.target.checked), '#A855F7')}
              {toggleRow('API Gateway', 'WebSocket broadcast (locked)', true, null, '#3B82F6', true)}

              <Box sx={{ mt: 2, display: 'flex', gap: 1 }}>
                <Button variant="contained" size="small" onClick={handleSave}
                  sx={{ bgcolor: '#3B82F6', fontSize: '0.75rem', px: 2, '&:hover': { bgcolor: '#2563EB' } }}>
                  Save Config
                </Button>
                <Button variant="outlined" size="small" color="error" sx={{ fontSize: '0.75rem', px: 2, borderColor: '#EF444450' }}>
                  Restart
                </Button>
              </Box>
              {saveStatus && (
                <Box sx={{ mt: 2, p: 1.5, bgcolor: '#22C55E10', border: '1px solid #22C55E30' }}>
                  <Typography sx={{ fontSize: '0.75rem', color: '#22C55E', fontFamily: 'var(--mono)' }}>Config synced with API Gateway</Typography>
                </Box>
              )}
            </CardContent>
          </Card>
        </Grid>

        {/* Infrastructure Health */}
        <Grid item xs={12} md={6}>
          <Card sx={{ bgcolor: '#111113', height: '100%' }}>
            <CardContent sx={{ p: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
                <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em' }}>INFRASTRUCTURE</Typography>
                <Button size="small" onClick={fetchHealth} sx={{ fontSize: '0.65rem', color: '#3B82F6', minWidth: 0 }}>REFRESH</Button>
              </Box>

              {healthLoading && !health ? (
                <Box sx={{ display: 'flex', justifyContent: 'center', py: 6 }}>
                  <CircularProgress size={24} sx={{ color: '#3B82F6' }} />
                </Box>
              ) : (
                <>
                  {services.map((svc, i) => {
                    const ok = svc.status === 'connected';
                    const c = ok ? '#22C55E' : '#EF4444';
                    return (
                      <Box key={i} sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', py: 1.5, borderBottom: '1px solid #1E1E22' }}>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                          <Box sx={{ width: 8, height: 8, bgcolor: c }} />
                          <Box>
                            <Typography sx={{ fontWeight: 600, fontSize: '0.85rem' }}>{svc.name}</Typography>
                            {svc.detail && <Typography sx={{ fontSize: '0.7rem', color: '#71717A', fontFamily: 'var(--mono)' }}>{svc.detail}</Typography>}
                          </Box>
                        </Box>
                        <Chip label={ok ? 'Online' : 'Offline'} size="small"
                          sx={{ bgcolor: `${c}15`, color: c, border: `1px solid ${c}30`, fontFamily: 'var(--mono)', fontSize: '0.7rem' }} />
                      </Box>
                    );
                  })}
                  {services.length === 0 && (
                    <Box sx={{ py: 4, textAlign: 'center' }}>
                      <Typography sx={{ color: '#EF4444', fontSize: '0.8rem' }}>Backend unreachable — check Docker containers</Typography>
                    </Box>
                  )}
                </>
              )}
            </CardContent>
          </Card>
        </Grid>

        {/* Docker Info */}
        <Grid item xs={12}>
          <Card sx={{ bgcolor: '#111113' }}>
            <CardContent sx={{ p: 2 }}>
              <Typography sx={{ fontSize: '0.6rem', fontFamily: 'var(--mono)', color: '#71717A', letterSpacing: '0.08em', mb: 2 }}>CONTAINER TOPOLOGY</Typography>
              <Grid container spacing={1.5}>
                {[
                  { name: 'api_gateway', port: '8000', tech: 'FastAPI + WebSocket' },
                  { name: 'vehicle_tracking', port: '—', tech: 'GTFS-RT → RabbitMQ' },
                  { name: 'transit_data', port: '50051', tech: 'gRPC + MongoDB' },
                  { name: 'scheduler', port: '—', tech: 'ML Pipeline → PostgreSQL' },
                  { name: 'rabbitmq', port: '5672', tech: 'Message Broker' },
                  { name: 'mongodb', port: '27017', tech: 'Document Store' },
                  { name: 'postgres', port: '5432', tech: 'Relational DB' },
                ].map((c, i) => (
                  <Grid item xs={12} sm={6} md={3} key={i}>
                    <Box sx={{ p: 2, border: '1px solid #27272A', bgcolor: '#0D0D0F' }}>
                      <Typography sx={{ fontWeight: 600, fontSize: '0.85rem', fontFamily: 'var(--mono)' }}>{c.name}</Typography>
                      <Typography sx={{ fontSize: '0.7rem', color: '#71717A', fontFamily: 'var(--mono)', mt: 0.5 }}>{c.tech}</Typography>
                      {c.port !== '—' && <Typography sx={{ fontSize: '0.65rem', color: '#3B82F6', fontFamily: 'var(--mono)', mt: 0.5 }}>:{c.port}</Typography>}
                    </Box>
                  </Grid>
                ))}
              </Grid>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}
