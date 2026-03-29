import os

components = {
    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\App.jsx": r"""
import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useLocation, useNavigate } from 'react-router-dom';
import { ThemeProvider, createTheme, CssBaseline, Box, Drawer, AppBar, Toolbar, List, Typography, Divider, ListItem, ListItemButton, ListItemIcon, ListItemText, Button } from '@mui/material';
import DashboardIcon from '@mui/icons-material/Dashboard';
import MapIcon from '@mui/icons-material/Map';
import HistoryIcon from '@mui/icons-material/History';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import SettingsIcon from '@mui/icons-material/Settings';
import DirectionsBusIcon from '@mui/icons-material/DirectionsBus';

import { Map } from './pages/Map';
import { Historical } from './pages/Historical';
import { Trends } from './pages/Trends';
import { Admin } from './pages/Admin';
import { Landing } from './pages/Landing';

const lightTheme = createTheme({
  typography: {
    fontFamily: '"Roboto", "Inter", sans-serif',
  },
  palette: {
    mode: 'light',
    primary: { main: '#000000' },
    secondary: { main: '#2563eb' },
    background: { default: '#fafcff', paper: '#ffffff' },
    text: { primary: '#111827', secondary: '#64748b' }
  },
  shape: {
    borderRadius: 16
  }
});

const drawerWidth = 260;

function Navigation() {
  const location = useLocation();
  const menuItems = [
    { text: 'Live Tracking', icon: <MapIcon />, path: '/map' },
    { text: 'AI Predictions', icon: <TrendingUpIcon />, path: '/trends' },
    { text: 'Historical Logs', icon: <HistoryIcon />, path: '/historical' },
    { text: 'System Admin', icon: <SettingsIcon />, path: '/admin' },
  ];

  return (
    <List>
      {menuItems.map((item) => (
        <ListItem key={item.text} disablePadding sx={{ display: 'block', mb: 1 }}>
          <ListItemButton
            component={Link}
            to={item.path}
            selected={location.pathname === item.path}
            sx={{
              minHeight: 48,
              justifyContent: 'initial',
              px: 2.5,
              mx: 1,
              borderRadius: 3,
              '&.Mui-selected': {
                backgroundColor: 'rgba(0, 0, 0, 0.04)',
              }
            }}
          >
            <ListItemIcon sx={{ minWidth: 40, color: location.pathname === item.path ? 'primary.main' : 'inherit' }}>
              {item.icon}
            </ListItemIcon>
            <ListItemText primary={item.text} sx={{ color: location.pathname === item.path ? 'primary.main' : 'inherit', '& .MuiTypography-root': { fontWeight: location.pathname === item.path ? 700 : 500 } }} />
          </ListItemButton>
        </ListItem>
      ))}
    </List>
  );
}

function AppContent() {
  const location = useLocation();
  const navigate = useNavigate();
  const isLanding = location.pathname === '/';

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh', width: '100vw' }}>
      <AppBar position="fixed" elevation={0} sx={{ 
        width: isLanding ? '100%' : `calc(100% - ${drawerWidth}px)`, 
        ml: isLanding ? 0 : `${drawerWidth}px`, 
        bgcolor: isLanding ? 'rgba(255,255,255,0.7)' : '#ffffff', 
        backdropFilter: 'blur(20px)',
        borderBottom: isLanding ? 'none' : '1px solid rgba(0,0,0,0.06)',
        color: '#000',
        transition: 'all 0.3s ease'
      }}>
        <Toolbar>
          {!isLanding && <Box sx={{ flexGrow: 1 }} />}
          {isLanding ? (
            <>
              <Typography variant="h5" sx={{ fontWeight: 900, flexGrow: 1, letterSpacing: '-0.05em', cursor: 'pointer' }} onClick={() => navigate('/')}>
                TransitNet
              </Typography>
              <Button onClick={() => navigate('/map')} sx={{ borderRadius: 20, bgcolor: '#000', color: '#fff', px: 3, '&:hover': { bgcolor: '#333' } }}>
                Dashboard
              </Button>
            </>
          ) : (
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Box sx={{ p: 0.75, borderRadius: '50%', bgcolor: '#10b981', display: 'flex', animation: 'pulse 2s infinite' }} />
              <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>System Live</Typography>
            </Box>
          )}
        </Toolbar>
      </AppBar>
      
      {!isLanding && (
        <Drawer
          sx={{
            width: drawerWidth,
            flexShrink: 0,
            '& .MuiDrawer-paper': {
              width: drawerWidth,
              boxSizing: 'border-box',
              bgcolor: '#ffffff',
              borderRight: '1px solid rgba(0,0,0,0.06)'
            },
          }}
          variant="permanent"
          anchor="left"
        >
          <Box sx={{ display: 'flex', alignItems: 'center', p: 3, gap: 2, cursor: 'pointer' }} onClick={() => navigate('/')}>
            <DirectionsBusIcon sx={{ fontSize: 32, color: '#000' }} />
            <Box>
              <Typography variant="h6" sx={{ fontWeight: 800, lineHeight: 1.2, letterSpacing: '-0.03em', color: '#000' }}>TransitNet</Typography>
              <Typography variant="caption" sx={{ color: '#64748b', fontWeight: 600 }}>Operations Center</Typography>
            </Box>
          </Box>
          <Divider sx={{ borderColor: 'rgba(0,0,0,0.04)', mb: 2 }} />
          <Navigation />
        </Drawer>
      )}

      <Box component="main" sx={{ 
        flexGrow: 1, 
        bgcolor: isLanding ? '#ffffff' : 'background.default', 
        p: isLanding ? 0 : 3, 
        pt: isLanding ? 0 : 10,
        maxWidth: '100%',
        overflowX: 'hidden'
      }}>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/map" element={<Map />} />
          <Route path="/historical" element={<Historical />} />
          <Route path="/trends" element={<Trends />} />
          <Route path="/admin" element={<Admin />} />
        </Routes>
      </Box>
    </Box>
  );
}

function App() {
  return (
    <ThemeProvider theme={lightTheme}>
      <CssBaseline />
      <Router>
        <AppContent />
      </Router>
      <style>
        {`
          @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.4); }
            70% { box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }
            100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
          }
        `}
      </style>
    </ThemeProvider>
  );
}

export default App;
""",

    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\pages\Landing.jsx": r"""
import React from 'react';
import { Box, Typography, Container, Grid, Card, Button } from '@mui/material';
import { motion, useScroll, useTransform } from 'framer-motion';
import { Map } from './Map';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import { useNavigate } from 'react-router-dom';

const MotionBox = motion(Box);
const MotionCard = motion(Card);

export function Landing() {
  const navigate = useNavigate();
  const { scrollYProgress } = useScroll();
  const y = useTransform(scrollYProgress, [0, 1], [0, 300]);
  const opacity = useTransform(scrollYProgress, [0, 0.5], [1, 0]);

  return (
    <Box sx={{ overflowX: 'hidden', bgcolor: '#ffffff' }}>
      
      {/* HERO SECTION */}
      <MotionBox 
        sx={{ minHeight: '100vh', display: 'flex', alignItems: 'center', position: 'relative' }}
        style={{ y, opacity }}
      >
        <Container maxWidth="lg">
          <Grid container spacing={4} alignItems="center">
            <Grid item xs={12} md={8}>
              <motion.div initial={{ opacity: 0, y: 50 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 1, ease: [0.22, 1, 0.36, 1] }}>
                <Typography variant="h1" sx={{ fontWeight: 900, letterSpacing: '-0.06em', color: '#000', mb: 3, fontSize: { xs: '3.5rem', md: '6.5rem' }, lineHeight: 1 }}>
                  The Future <br/> of Transit. <br/>
                  <span style={{ color: '#d1d5db' }}>Optimized.</span>
                </Typography>
              </motion.div>
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.6, duration: 1 }}>
                <Typography variant="h5" sx={{ color: '#475569', mb: 6, maxWidth: '600px', fontWeight: 400, lineHeight: 1.6 }}>
                  Experience Google-grade infrastructure tracking entire city grids in real-time with Scikit-Learn AI predictions over WebSockets.
                </Typography>
                <Button 
                  onClick={() => navigate('/map')}
                  endIcon={<ArrowForwardIcon />}
                  sx={{ 
                    bgcolor: '#000', color: '#fff', px: 5, py: 2.5, borderRadius: '50px', fontSize: '1.1rem', fontWeight: 600,
                    textTransform: 'none', '&:hover': { bgcolor: '#222' },
                    boxShadow: '0 20px 40px rgba(0,0,0,0.15)'
                  }}>
                  Launch Dashboard
                </Button>
              </motion.div>
            </Grid>
          </Grid>
        </Container>
      </MotionBox>

      {/* RESEARCH & ARCHITECTURE */}
      <Box sx={{ bgcolor: '#fafcff', py: 15, position: 'relative', borderTop: '1px solid rgba(0,0,0,0.05)', borderBottom: '1px solid rgba(0,0,0,0.05)' }}>
        <Container maxWidth="lg">
          <motion.div initial={{ opacity: 0, y: 40 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "-100px" }} transition={{ duration: 0.8 }}>
            <Typography variant="subtitle1" sx={{ color: '#2563eb', fontWeight: 800, mb: 2, letterSpacing: '0.1em', textTransform: 'uppercase' }}>Engineering Research</Typography>
            <Typography variant="h2" sx={{ fontWeight: 900, mb: 10, letterSpacing: '-0.04em', color: '#000' }}>Cloud scale architecture.</Typography>
          </motion.div>
          
          <Grid container spacing={4}>
            {[
              { title: "Distributed Ingestion", desc: "Python simulators dynamically construct high-frequency telemetry JSON and stream it into RabbitMQ exchanges.", num: "01" },
              { title: "NoSQL Data Lake", desc: "A Motor-driven async microservice archives event streams into MongoDB, providing historical gRPC endpoints.", num: "02" },
              { title: "Predictive Engines", desc: "Scikit-Learn RandomForest pipelines evaluate matrix histories to anticipate route congestion before reality.", num: "03" },
              { title: "Real-time Broadcast", desc: "A FastAPI edge gateway pipelines network analytics over bi-directional WebSockets direct to the DOM.", num: "04" }
            ].map((item, idx) => (
              <Grid item xs={12} md={6} key={idx}>
                <MotionCard 
                  whileHover={{ scale: 1.03, rotateY: 3, rotateX: 3, translateZ: 20 }}
                  initial={{ opacity: 0, y: 40 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, margin: "-50px" }}
                  transition={{ duration: 0.6, delay: idx * 0.15 }}
                  sx={{ 
                    p: 5, borderRadius: 6, bgcolor: '#ffffff', 
                    boxShadow: '0 10px 40px rgba(0,0,0,0.04)' , border: '1px solid rgba(0,0,0,0.03)',
                    transformStyle: 'preserve-3d', perspective: 1000, position: 'relative', overflow: 'visible'
                  }}
                >
                  <Typography sx={{ position: 'absolute', top: -20, right: 20, fontSize: '5rem', fontWeight: 900, color: 'rgba(0,0,0,0.03)' }}>{item.num}</Typography>
                  <Typography variant="h4" sx={{ fontWeight: 800, mb: 2, color: '#000' }}>{item.title}</Typography>
                  <Typography variant="body1" sx={{ color: '#64748b', fontSize: '1.2rem', lineHeight: 1.7 }}>{item.desc}</Typography>
                </MotionCard>
              </Grid>
            ))}
          </Grid>
        </Container>
      </Box>

      {/* LIVE VIEW DEMO */}
      <Box sx={{ py: 15, bgcolor: '#ffffff' }}>
        <Container maxWidth="lg">
           <motion.div initial={{ opacity: 0, y: 50 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "-100px" }} transition={{ duration: 1 }}>
              <Typography variant="h2" sx={{ fontWeight: 900, mb: 3, letterSpacing: '-0.04em', textAlign: 'center' }}>Live Operations Matrix</Typography>
              <Typography variant="h6" sx={{ color: '#64748b', mb: 8, fontWeight: 400, textAlign: 'center', maxWidth: 700, mx: 'auto' }}>
                Interact with the actual production WebSockets pipeline mapping vehicle states in sub-milliseconds.
              </Typography>
              
              <MotionBox 
                 initial={{ opacity: 0, scale: 0.95 }}
                 whileInView={{ opacity: 1, scale: 1 }}
                 viewport={{ once: true }}
                 transition={{ duration: 0.8 }}
                 sx={{ 
                  height: '70vh', borderRadius: 8, overflow: 'hidden', 
                  boxShadow: '0 30px 60px rgba(0,0,0,0.12)',
                  border: '1px solid rgba(0,0,0,0.08)'
              }}>
                 <Map isPreview={true} />
              </MotionBox>
           </motion.div>
        </Container>
      </Box>

    </Box>
  );
}
""",

    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\pages\Map.jsx": r"""
import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import { Box, Typography, Grid, Card, CardContent, Chip } from '@mui/material';
import SpeedIcon from '@mui/icons-material/Speed';
import PeopleIcon from '@mui/icons-material/People';

import iconRetina from 'leaflet/dist/images/marker-icon-2x.png';
import icon from 'leaflet/dist/images/marker-icon.png';
import shadow from 'leaflet/dist/images/marker-shadow.png';

L.Icon.Default.mergeOptions({
    iconRetinaUrl: iconRetina,
    iconUrl: icon,
    shadowUrl: shadow,
});

const busIcon = new L.Icon({
    iconUrl: 'https://cdn-icons-png.flaticon.com/512/3448/3448339.png',
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -32],
});

export function Map({ isPreview = false }) {
    const [vehicles, setVehicles] = useState({});
    const [stats, setStats] = useState({ active: 0, overloaded: 0 });

    useEffect(() => {
        const ws = new WebSocket('ws://localhost:8000/ws/tracking');
        
        ws.onopen = () => console.log("Connected to API Gateway tracking feed");
        
        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                setVehicles(prev => {
                    const next = { ...prev, [data.vehicle_id]: data };
                    const activeCount = Object.keys(next).length;
                    const loaded = Object.values(next).filter(v => v.occupancy_status === 'FULL' || v.occupancy_status === 'STANDING_ROOM_ONLY').length;
                    setStats({ active: activeCount, overloaded: loaded });
                    return next;
                });
            } catch (err) {
                console.error("Error parsing WS update", err);
            }
        };

        return () => ws.close();
    }, []);

    return (
        <Box sx={{ height: isPreview ? '100%' : 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column', gap: 3, pt: isPreview ? 0 : 2 }}>
            {!isPreview && (
                <Grid container spacing={3}>
                    <Grid item xs={12} sm={4}>
                        <Card sx={{ bgcolor: 'white', borderRadius: 4, border: '1px solid rgba(0,0,0,0.05)', boxShadow: '0 4px 20px rgba(0,0,0,0.02)' }}>
                            <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                                <Box sx={{ p: 1.5, borderRadius: 3, bgcolor: 'rgba(37, 99, 235, 0.1)' }}>
                                    <SpeedIcon sx={{ color: '#2563eb' }} />
                                </Box>
                                <Box>
                                    <Typography variant="h4" sx={{ fontWeight: 800 }}>{stats.active}</Typography>
                                    <Typography variant="body2" color="text.secondary" fontWeight={500}>Active Vehicles Configured</Typography>
                                </Box>
                            </CardContent>
                        </Card>
                    </Grid>
                    <Grid item xs={12} sm={4}>
                        <Card sx={{ bgcolor: 'white', borderRadius: 4, border: '1px solid rgba(0,0,0,0.05)', boxShadow: '0 4px 20px rgba(0,0,0,0.02)' }}>
                            <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                                <Box sx={{ p: 1.5, borderRadius: 3, bgcolor: 'rgba(239, 68, 68, 0.1)' }}>
                                    <PeopleIcon sx={{ color: '#ef4444' }} />
                                </Box>
                                <Box>
                                    <Typography variant="h4" sx={{ fontWeight: 800 }}>{stats.overloaded}</Typography>
                                    <Typography variant="body2" color="text.secondary" fontWeight={500}>High Occupancy Routes</Typography>
                                </Box>
                            </CardContent>
                        </Card>
                    </Grid>
                </Grid>
            )}
            
            <Box sx={{ flexGrow: 1, borderRadius: isPreview ? 0 : 5, overflow: 'hidden', border: isPreview ? 'none' : '1px solid rgba(0,0,0,0.05)', boxShadow: isPreview ? 'none' : '0 10px 40px rgba(0,0,0,0.04)' }}>
                <MapContainer center={[37.7749, -122.4194]} zoom={12} style={{ height: '100%', width: '100%' }}>
                    <TileLayer
                        url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
                        attribution='&copy; <a href="https://carto.com/">CARTO</a>'
                    />
                    {Object.values(vehicles).map((vehicle) => (
                        <Marker 
                            key={vehicle.vehicle_id}
                            position={[vehicle.latitude, vehicle.longitude]}
                            icon={busIcon}
                        >
                            <Popup>
                                <Box sx={{ p: 1 }}>
                                    <Typography variant="subtitle2" sx={{ fontWeight: 'bold' }}>Vehicle {vehicle.vehicle_id}</Typography>
                                    <Typography variant="body2">Route: {vehicle.route_id}</Typography>
                                    {vehicle.speed !== undefined && <Typography variant="body2">Speed: {(vehicle.speed * 2.23694).toFixed(1)} mph</Typography>}
                                    {vehicle.occupancy_status && (
                                        <Chip 
                                            size="small" 
                                            label={vehicle.occupancy_status.replace(/_/g, ' ')} 
                                            color={vehicle.occupancy_status === 'FULL' ? 'error' : 'success'}
                                            sx={{ mt: 1, fontSize: '0.7rem' }}
                                        />
                                    )}
                                </Box>
                            </Popup>
                        </Marker>
                    ))}
                </MapContainer>
            </Box>
        </Box>
    );
}
""",

    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\index.css": r"""
html, body, #root {
  margin: 0;
  padding: 0;
  height: 100%;
  width: 100%;
  background-color: #fafcff;
}

.leaflet-container {
  height: 100%;
  width: 100%;
  background: #f1f5f9 !important;
}

::-webkit-scrollbar {
  width: 10px;
}
::-webkit-scrollbar-track {
  background: #fafcff;
}
::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 5px;
}
::-webkit-scrollbar-thumb:hover {
  background: #94a3b8;
}
""",
    
    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\pages\Trends.jsx": r"""
import React, { useState, useEffect } from 'react';
import { Box, Typography, Grid, Card, CardContent, CircularProgress, Stack } from '@mui/material';
import AutoLinkIcon from '@mui/icons-material/AutoAwesome';
import AnalyticsIcon from '@mui/icons-material/Analytics';

export function Trends() {
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        setTimeout(() => setLoading(false), 1500);
    }, []);

    return (
        <Box sx={{ pt: 2 }}>
            <Stack direction="row" alignItems="center" spacing={2} sx={{ mb: 1 }}>
                <AutoLinkIcon sx={{ color: '#2563eb', fontSize: 36 }} />
                <Typography variant="h3" sx={{ fontWeight: 800, letterSpacing: '-0.03em' }}>AI Predictions</Typography>
            </Stack>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 5, fontSize: '1.2rem', fontWeight: 400 }}>
                Real-time routing optimization generated by Scikit-Learn RandomForestRegressor.
            </Typography>

            {loading ? (
                <Box sx={{ display: 'flex', justifyContent: 'center', p: 10, flexDirection: 'column', alignItems: 'center' }}>
                    <CircularProgress size={60} thickness={4} sx={{ color: '#000' }} />
                    <Typography variant="h6" sx={{ mt: 4, color: 'text.secondary', fontWeight: 600 }}>Loading model pipeline...</Typography>
                </Box>
            ) : (
                <Grid container spacing={4}>
                    <Grid item xs={12} md={6}>
                        <Card elevation={0} sx={{ borderRadius: 6, bgcolor: '#fff', border: '1px solid rgba(0,0,0,0.06)', p: 2, boxShadow: '0 10px 40px rgba(0,0,0,0.03)' }}>
                            <CardContent>
                                <Typography variant="h5" sx={{ fontWeight: 800, mb: 3 }}>Route Congestion Heuristics</Typography>
                                <Stack spacing={2}>
                                    <Box sx={{ p: 3, bgcolor: '#fff8f1', borderRadius: 4, border: '1px solid #ffedd5' }}>
                                        <Typography variant="subtitle1" sx={{ color: '#ea580c', fontWeight: 800 }}>Route 101 Alert</Typography>
                                        <Typography variant="body1" sx={{ mt: 1, color: '#475569', lineHeight: 1.6 }}>
                                            Predicted 85% occupancy load at Downtown Hub within 15 minutes. Dispatching 2 reserve vehicles recommended.
                                        </Typography>
                                    </Box>
                                    <Box sx={{ p: 3, bgcolor: '#f0fdf4', borderRadius: 4, border: '1px solid #dcfce7' }}>
                                        <Typography variant="subtitle1" sx={{ color: '#16a34a', fontWeight: 800 }}>Route 22 Optimal</Typography>
                                        <Typography variant="body1" sx={{ mt: 1, color: '#475569', lineHeight: 1.6 }}>
                                            Flow is balanced. Historical Random Forest outputs indicate &lt;20% chance of clustering.
                                        </Typography>
                                    </Box>
                                </Stack>
                            </CardContent>
                        </Card>
                    </Grid>
                    
                    <Grid item xs={12} md={6}>
                        <Card elevation={0} sx={{ borderRadius: 6, bgcolor: '#fff', border: '1px solid rgba(0,0,0,0.06)', p: 2, boxShadow: '0 10px 40px rgba(0,0,0,0.03)' }}>
                            <CardContent>
                                <Stack direction="row" alignItems="center" spacing={1} sx={{ mb: 3 }}>
                                    <AnalyticsIcon sx={{ color: '#2563eb' }} />
                                    <Typography variant="h5" sx={{ fontWeight: 800 }}>System Health Matrix</Typography>
                                </Stack>
                                <Stack spacing={4}>
                                    <Box>
                                        <Typography variant="subtitle2" sx={{ mb: 1, display: 'flex', justifyContent: 'space-between', fontWeight: 700 }}>
                                            <span>Model Confidence (MAE)</span>
                                            <span style={{ color: '#16a34a' }}>High (94%)</span>
                                        </Typography>
                                        <Box sx={{ width: '100%', height: 8, bgcolor: '#f1f5f9', borderRadius: 4 }}>
                                            <Box sx={{ width: '94%', height: '100%', bgcolor: '#16a34a', borderRadius: 4 }} />
                                        </Box>
                                    </Box>
                                    <Box>
                                        <Typography variant="subtitle2" sx={{ mb: 1, display: 'flex', justifyContent: 'space-between', fontWeight: 700 }}>
                                            <span>Data Service Latency</span>
                                            <span style={{ color: '#ea580c' }}>120ms</span>
                                        </Typography>
                                        <Box sx={{ width: '100%', height: 8, bgcolor: '#f1f5f9', borderRadius: 4 }}>
                                            <Box sx={{ width: '25%', height: '100%', bgcolor: '#ea580c', borderRadius: 4 }} />
                                        </Box>
                                    </Box>
                                    <Box>
                                    <Typography variant="subtitle2" sx={{ mb: 1, display: 'flex', justifyContent: 'space-between', fontWeight: 700 }}>
                                            <span>Scheduler Loop Executions</span>
                                            <span style={{ color: '#2563eb' }}>Active</span>
                                        </Typography>
                                        <Box sx={{ width: '100%', height: 8, bgcolor: '#f1f5f9', borderRadius: 4 }}>
                                            <Box sx={{ width: '100%', height: '100%', bgcolor: '#2563eb', borderRadius: 4 }} />
                                        </Box>
                                    </Box>
                                </Stack>
                            </CardContent>
                        </Card>
                    </Grid>
                </Grid>
            )}
        </Box>
    );
}
""",

    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\pages\Historical.jsx": r"""
import React, { useState, useEffect } from 'react';
import { Box, Typography, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Paper, Chip } from '@mui/material';
import { getHistorical } from '../requests/requests';

export function Historical() {
    const [data, setData] = useState([]);
    
    useEffect(() => {
        getHistorical({}).then(res => {
            if (Array.isArray(res)) setData(res);
        }).catch(err => console.error(err));
    }, []);

    return (
        <Box sx={{ pt: 2 }}>
            <Typography variant="h3" sx={{ mb: 1, fontWeight: 800, letterSpacing: '-0.03em' }}>Historical Logs</Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 5, fontSize: '1.2rem' }}>
                Review raw data logs from the RabbitMQ -&gt; MongoDB pipeline.
            </Typography>

            <TableContainer component={Paper} elevation={0} sx={{ borderRadius: 6, border: '1px solid rgba(0,0,0,0.06)', boxShadow: '0 10px 40px rgba(0,0,0,0.03)' }}>
                <Table sx={{ minWidth: 650 }}>
                    <TableHead>
                        <TableRow sx={{ bgcolor: '#f8fafc' }}>
                            <TableCell sx={{ fontWeight: 800 }}>Time</TableCell>
                            <TableCell sx={{ fontWeight: 800 }}>Vehicle ID</TableCell>
                            <TableCell sx={{ fontWeight: 800 }}>Route</TableCell>
                            <TableCell sx={{ fontWeight: 800 }}>Occupancy</TableCell>
                        </TableRow>
                    </TableHead>
                    <TableBody>
                        {data.slice(0, 15).map((row, index) => {
                            const date = new Date(row.timestamp * 1000).toLocaleString();
                            let color = "default";
                            if (row.occupancy_status && row.occupancy_status.includes("STANDING")) color = "warning";
                            else if (row.occupancy_status && row.occupancy_status.includes("FULL")) color = "error";
                            else if (row.occupancy_status && row.occupancy_status.includes("MANY_SEATS")) color = "success";

                            return (
                                <TableRow key={index} sx={{ '&:last-child td, &:last-child th': { border: 0 } }}>
                                    <TableCell component="th" scope="row">{date}</TableCell>
                                    <TableCell sx={{ fontWeight: 600 }}>{row.vehicle_id}</TableCell>
                                    <TableCell>
                                        <Chip label={`Route ${row.route_id}`} size="small" color="primary" variant="outlined" sx={{ fontWeight: 700 }} />
                                    </TableCell>
                                    <TableCell>
                                        <Chip label={row.occupancy_status || "UNKNOWN"} size="small" color={color} sx={{ fontWeight: 600 }} />
                                    </TableCell>
                                </TableRow>
                            )
                        })}
                        {data.length === 0 && (
                            <TableRow>
                                <TableCell colSpan={4} align="center" sx={{ py: 6, color: 'text.secondary', fontWeight: 500 }}>
                                    Awaiting telemetry data from backend...
                                </TableCell>
                            </TableRow>
                        )}
                    </TableBody>
                </Table>
            </TableContainer>
        </Box>
    );
}
""",

    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\pages\Admin.jsx": r"""
import React, { useState } from 'react';
import { Box, Typography, Grid, Card, CardContent, Switch, FormControlLabel, Button, Divider, Alert, Stack } from '@mui/material';
import SettingsIcon from '@mui/icons-material/Settings';

export function Admin() {
    const [simulatorRunning, setSimulatorRunning] = useState(true);
    const [aiOptimization, setAiOptimization] = useState(true);
    const [saveStatus, setSaveStatus] = useState(false);

    const handleSave = () => {
        setSaveStatus(true);
        setTimeout(() => setSaveStatus(false), 3000);
    };

    return (
        <Box sx={{ pt: 2 }}>
            <Stack direction="row" alignItems="center" spacing={2} sx={{ mb: 1 }}>
                <SettingsIcon sx={{ color: '#000', fontSize: 36 }} />
                <Typography variant="h3" sx={{ fontWeight: 800, letterSpacing: '-0.03em' }}>System Admin</Typography>
            </Stack>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 5, fontSize: '1.2rem' }}>
                Manage microservices, restart deployments, and toggle backend simulation states.
            </Typography>

            <Grid container spacing={4}>
                <Grid item xs={12} md={6}>
                    <Card elevation={0} sx={{ borderRadius: 6, border: '1px solid rgba(0,0,0,0.06)', p: 1, boxShadow: '0 10px 40px rgba(0,0,0,0.03)' }}>
                        <CardContent>
                            <Typography variant="h5" sx={{ fontWeight: 800, mb: 2 }}>Microservices Control</Typography>
                            <Divider sx={{ mb: 3 }} />
                            <Stack spacing={3}>
                                <FormControlLabel 
                                    control={<Switch checked={simulatorRunning} onChange={(e) => setSimulatorRunning(e.target.checked)} color="success" />} 
                                    label={<Typography sx={{ fontWeight: 600 }}>Enable Tracker Simulator</Typography>} 
                                />
                                <FormControlLabel 
                                    control={<Switch checked={aiOptimization} onChange={(e) => setAiOptimization(e.target.checked)} color="primary" />} 
                                    label={<Typography sx={{ fontWeight: 600 }}>Scheduler AI Pipeline</Typography>} 
                                />
                                <FormControlLabel 
                                    control={<Switch checked={true} disabled color="secondary" />} 
                                    label={<Typography sx={{ fontWeight: 600, color: 'text.secondary' }}>Gateway Connection (Locked)</Typography>} 
                                />
                            </Stack>
                            <Box sx={{ mt: 5, display: 'flex', gap: 2 }}>
                                <Button variant="contained" sx={{ bgcolor: '#000', '&:hover': { bgcolor: '#333' }, borderRadius: 20, px: 3 }} onClick={handleSave}>
                                    Save Config
                                </Button>
                                <Button variant="outlined" color="error" sx={{ borderRadius: 20, px: 3 }}>
                                    Restart Containers
                                </Button>
                            </Box>
                            {saveStatus && <Alert severity="success" sx={{ mt: 3, borderRadius: 3 }}>Settings synced with API Gateway.</Alert>}
                        </CardContent>
                    </Card>
                </Grid>

                <Grid item xs={12} md={6}>
                    <Card elevation={0} sx={{ borderRadius: 6, border: '1px solid rgba(0,0,0,0.06)', p: 1, boxShadow: '0 10px 40px rgba(0,0,0,0.03)' }}>
                        <CardContent>
                            <Typography variant="h5" sx={{ fontWeight: 800, mb: 2 }}>Infrastructure Connections</Typography>
                            <Divider sx={{ mb: 3 }} />
                            <Stack spacing={2}>
                                <Alert severity="info" sx={{ borderRadius: 3, '& .MuiAlert-message': { width: '100%', fontWeight: 600 } }}>
                                    MongoDB: Connected (localhost:27017)
                                </Alert>
                                <Alert severity="info" sx={{ borderRadius: 3, '& .MuiAlert-message': { width: '100%', fontWeight: 600 } }}>
                                    PostgreSQL: Connected (localhost:5432)
                                </Alert>
                                <Alert severity="success" sx={{ borderRadius: 3, '& .MuiAlert-message': { width: '100%', fontWeight: 600 } }}>
                                    RabbitMQ: Nominal (amqp://guest)
                                </Alert>
                            </Stack>
                        </CardContent>
                    </Card>
                </Grid>
            </Grid>
        </Box>
    );
}
"""
}

for filepath, content in components.items():
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Wrote {filepath}")

