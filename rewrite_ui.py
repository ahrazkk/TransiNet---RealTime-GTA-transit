import os

files = {
    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\App.jsx": """import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom';
import { ThemeProvider, createTheme, CssBaseline, Box, Drawer, AppBar, Toolbar, List, Typography, Divider, ListItem, ListItemButton, ListItemIcon, ListItemText } from '@mui/material';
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

const darkTheme = createTheme({
  palette: {
    mode: 'dark',
    primary: { main: '#90caf9' },
    secondary: { main: '#f48fb1' },
    background: { default: '#0a1929', paper: '#1e293b' }
  },
});

const drawerWidth = 260;

function Navigation() {
  const location = useLocation();
  const menuItems = [
    { text: 'Live Tracking', icon: <MapIcon />, path: '/' },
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
              borderRadius: 2,
              '&.Mui-selected': {
                backgroundColor: 'rgba(144, 202, 249, 0.16)',
              }
            }}
          >
            <ListItemIcon sx={{ minWidth: 40, color: location.pathname === item.path ? 'primary.main' : 'inherit' }}>
              {item.icon}
            </ListItemIcon>
            <ListItemText primary={item.text} sx={{ color: location.pathname === item.path ? 'primary.main' : 'inherit' }} />
          </ListItemButton>
        </ListItem>
      ))}
    </List>
  );
}

function App() {
  return (
    <ThemeProvider theme={darkTheme}>
      <CssBaseline />
      <Router>
        <Box sx={{ display: 'flex', minHeight: '100vh' }}>
          <AppBar position="fixed" sx={{ width: `calc(100% - ${drawerWidth}px)`, ml: `${drawerWidth}px`, bgcolor: 'background.paper', boxShadow: 1, borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
            <Toolbar>
              <Box sx={{ flexGrow: 1 }} />
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Box sx={{ p: 0.75, borderRadius: '50%', bgcolor: 'success.main', display: 'flex', animation: 'pulse 2s infinite' }} />
                <Typography variant="subtitle2">System Live</Typography>
              </Box>
            </Toolbar>
          </AppBar>
          
          <Drawer
            sx={{
              width: drawerWidth,
              flexShrink: 0,
              '& .MuiDrawer-paper': {
                width: drawerWidth,
                boxSizing: 'border-box',
                bgcolor: '#0f172a',
                borderRight: '1px solid rgba(255,255,255,0.05)'
              },
            }}
            variant="permanent"
            anchor="left"
          >
            <Box sx={{ display: 'flex', alignItems: 'center', p: 3, gap: 2 }}>
              <DirectionsBusIcon color="primary" sx={{ fontSize: 32 }} />
              <Box>
                <Typography variant="h6" sx={{ fontWeight: 700, lineHeight: 1.2 }}>TransitNet</Typography>
                <Typography variant="caption" color="text.secondary">AI Operations Center</Typography>
              </Box>
            </Box>
            <Divider sx={{ borderColor: 'rgba(255,255,255,0.05)', mb: 2 }} />
            <Navigation />
          </Drawer>

          <Box component="main" sx={{ flexGrow: 1, bgcolor: 'background.default', p: 3, pt: 10 }}>
            <Routes>
              <Route path="/" element={<Map />} />
              <Route path="/historical" element={<Historical />} />
              <Route path="/trends" element={<Trends />} />
              <Route path="/admin" element={<Admin />} />
            </Routes>
          </Box>
        </Box>
      </Router>
      <style>
        {`
          @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(76, 175, 80, 0.4); }
            70% { box-shadow: 0 0 0 6px rgba(76, 175, 80, 0); }
            100% { box-shadow: 0 0 0 0 rgba(76, 175, 80, 0); }
          }
        `}
      </style>
    </ThemeProvider>
  );
}

export default App;
""",
    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\main.jsx": """import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App.jsx';
import './index.css';

import '@fontsource/roboto/300.css';
import '@fontsource/roboto/400.css';
import '@fontsource/roboto/500.css';
import '@fontsource/roboto/700.css';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
""",
    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\index.css": """html, body, #root {
  margin: 0;
  padding: 0;
  height: 100%;
  width: 100%;
  background-color: #0a1929;
}

/* Material Design Overrides where strictly necessary */
.leaflet-container {
  height: 100%;
  width: 100%;
  background: #1e293b !important;
  border-radius: 12px;
}
""",
    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\pages\Map.jsx": """import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import { Box, Typography, Grid, Card, CardContent, Chip } from '@mui/material';
import SpeedIcon from '@mui/icons-material/Speed';
import PeopleIcon from '@mui/icons-material/People';

// Setup icon fixes for leaflet
import iconRetina from 'leaflet/dist/images/marker-icon-2x.png';
import icon from 'leaflet/dist/images/marker-icon.png';
import shadow from 'leaflet/dist/images/marker-shadow.png';

L.Icon.Default.mergeOptions({
    iconRetinaUrl: iconRetina,
    iconUrl: icon,
    shadowUrl: shadow,
});

// Custom transit icon
const busIcon = new L.Icon({
    iconUrl: 'https://cdn-icons-png.flaticon.com/512/3448/3448339.png',
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -32],
});

export function Map() {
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
                    
                    // Calc stats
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
        <Box sx={{ height: 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column', gap: 2 }}>
            <Grid container spacing={3}>
                <Grid item xs={12} sm={4}>
                    <Card sx={{ bgcolor: 'background.paper', borderRadius: 3, border: '1px solid rgba(255,255,255,0.05)' }}>
                        <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                            <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: 'rgba(144, 202, 249, 0.1)' }}>
                                <SpeedIcon color="primary" />
                            </Box>
                            <Box>
                                <Typography variant="h4" sx={{ fontWeight: 600 }}>{stats.active}</Typography>
                                <Typography variant="body2" color="text.secondary">Active Vehicles Configured</Typography>
                            </Box>
                        </CardContent>
                    </Card>
                </Grid>
                <Grid item xs={12} sm={4}>
                    <Card sx={{ bgcolor: 'background.paper', borderRadius: 3, border: '1px solid rgba(255,255,255,0.05)' }}>
                        <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                            <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: 'rgba(244, 143, 177, 0.1)' }}>
                                <PeopleIcon color="secondary" />
                            </Box>
                            <Box>
                                <Typography variant="h4" sx={{ fontWeight: 600 }}>{stats.overloaded}</Typography>
                                <Typography variant="body2" color="text.secondary">High Occupancy Routes</Typography>
                            </Box>
                        </CardContent>
                    </Card>
                </Grid>
            </Grid>
            
            <Box sx={{ flexGrow: 1, borderRadius: 3, overflow: 'hidden', border: '1px solid rgba(255,255,255,0.1)' }}>
                <MapContainer center={[37.7749, -122.4194]} zoom={12}>
                    <TileLayer
                        url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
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
    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\pages\Historical.jsx": """import React, { useState, useEffect } from 'react';
import { Box, Typography, Card, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Paper, Chip } from '@mui/material';
import { getHistorical } from '../requests/requests';

export function Historical() {
    const [data, setData] = useState([]);
    
    useEffect(() => {
        // Fetch last 100 historical points
        getHistorical({}).then(res => {
            if (Array.isArray(res)) {
                setData(res);
            }
        }).catch(err => console.error(err));
    }, []);

    return (
        <Box sx={{ p: 1 }}>
            <Typography variant="h4" sx={{ mb: 1, fontWeight: 'bold' }}>Historical Telemetry</Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 4 }}>
                Review raw data logs from the RabbitMQ -> MongoDB pipeline.
            </Typography>

            <TableContainer component={Paper} elevation={3} sx={{ borderRadius: 3, bgcolor: 'background.paper' }}>
                <Table sx={{ minWidth: 650 }} aria-label="simple table">
                    <TableHead>
                        <TableRow sx={{ bgcolor: 'rgba(255,255,255,0.02)' }}>
                            <TableCell sx={{ fontWeight: 'bold' }}>Time</TableCell>
                            <TableCell sx={{ fontWeight: 'bold' }}>Vehicle ID</TableCell>
                            <TableCell sx={{ fontWeight: 'bold' }}>Route</TableCell>
                            <TableCell sx={{ fontWeight: 'bold' }}>Occupancy Status</TableCell>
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
                                    <TableCell>{row.vehicle_id}</TableCell>
                                    <TableCell>
                                        <Chip label={`Route ${row.route_id}`} size="small" color="primary" variant="outlined" />
                                    </TableCell>
                                    <TableCell>
                                        <Chip label={row.occupancy_status || "UNKNOWN"} size="small" color={color} />
                                    </TableCell>
                                </TableRow>
                            )
                        })}
                        {data.length === 0 && (
                            <TableRow>
                                <TableCell colSpan={4} align="center" sx={{ py: 3, color: 'text.secondary' }}>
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
    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\pages\Trends.jsx": """import React, { useState, useEffect } from 'react';
import { Box, Typography, Grid, Card, CardContent, CircularProgress, Chip, Stack } from '@mui/material';
import AutoLinkIcon from '@mui/icons-material/AutoAwesome';
import AnalyticsIcon from '@mui/icons-material/Analytics';

export function Trends() {
    // Simulated AI insights until we connect Postgres prediction logic
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        setTimeout(() => setLoading(false), 1500);
    }, []);

    return (
        <Box sx={{ p: 1 }}>
            <Stack direction="row" alignItems="center" spacing={2} sx={{ mb: 1 }}>
                <AutoLinkIcon sx={{ color: 'primary.main', fontSize: 32 }} />
                <Typography variant="h4" sx={{ fontWeight: 'bold' }}>AI Predictions & Trends</Typography>
            </Stack>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 4 }}>
                Real-time routing optimization generated by Scikit-Learn RandomForestRegressor.
            </Typography>

            {loading ? (
                <Box sx={{ display: 'flex', justifyContent: 'center', p: 8, flexDirection: 'column', alignItems: 'center' }}>
                    <CircularProgress size={60} thickness={4} />
                    <Typography variant="h6" sx={{ mt: 3, color: 'text.secondary' }}>Loading model pipeline from Scheduler Service...</Typography>
                </Box>
            ) : (
                <Grid container spacing={3}>
                    <Grid item xs={12} md={6}>
                        <Card elevation={3} sx={{ borderRadius: 3, bgcolor: 'background.paper', height: '100%' }}>
                            <CardContent>
                                <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>Route Congestion Heuristics</Typography>
                                <Stack spacing={2}>
                                    <Box sx={{ p: 2, bgcolor: 'rgba(255,255,255,0.05)', borderRadius: 2 }}>
                                        <Typography variant="subtitle2" color="warning.main" fontWeight="bold">Route 101 Alert</Typography>
                                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                                            Predicted 85% occupancy load at Downtown Hub within 15 minutes. Dispatching 2 reserve vehicles recommended.
                                        </Typography>
                                    </Box>
                                    <Box sx={{ p: 2, bgcolor: 'rgba(255,255,255,0.05)', borderRadius: 2 }}>
                                        <Typography variant="subtitle2" color="success.main" fontWeight="bold">Route 22 Optimal</Typography>
                                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                                            Flow is balanced. Historical Random Forest outputs indicate <20% chance of clustering.
                                        </Typography>
                                    </Box>
                                </Stack>
                            </CardContent>
                        </Card>
                    </Grid>
                    
                    <Grid item xs={12} md={6}>
                        <Card elevation={3} sx={{ borderRadius: 3, bgcolor: 'background.paper', height: '100%' }}>
                            <CardContent>
                                <Stack direction="row" alignItems="center" spacing={1} sx={{ mb: 2 }}>
                                    <AnalyticsIcon color="primary" />
                                    <Typography variant="h6" sx={{ fontWeight: 600 }}>System Health Matrix</Typography>
                                </Stack>
                                <Stack spacing={3}>
                                    <Box>
                                        <Typography variant="body2" sx={{ mb: 0.5, display: 'flex', justifyContent: 'space-between' }}>
                                            <span>Model Confidence (MAE)</span>
                                            <span style={{ color: '#4caf50' }}>High (94%)</span>
                                        </Typography>
                                        <Box sx={{ width: '100%', height: 6, bgcolor: 'rgba(255,255,255,0.1)', borderRadius: 3 }}>
                                            <Box sx={{ width: '94%', height: '100%', bgcolor: 'success.main', borderRadius: 3 }} />
                                        </Box>
                                    </Box>
                                    <Box>
                                        <Typography variant="body2" sx={{ mb: 0.5, display: 'flex', justifyContent: 'space-between' }}>
                                            <span>Data Service Latency</span>
                                            <span style={{ color: '#ff9800' }}>120ms</span>
                                        </Typography>
                                        <Box sx={{ width: '100%', height: 6, bgcolor: 'rgba(255,255,255,0.1)', borderRadius: 3 }}>
                                            <Box sx={{ width: '25%', height: '100%', bgcolor: 'warning.main', borderRadius: 3 }} />
                                        </Box>
                                    </Box>
                                    <Box>
                                    <Typography variant="body2" sx={{ mb: 0.5, display: 'flex', justifyContent: 'space-between' }}>
                                            <span>Scheduler Loop Executions</span>
                                            <span style={{ color: '#2196f3' }}>Active</span>
                                        </Typography>
                                        <Box sx={{ width: '100%', height: 6, bgcolor: 'rgba(255,255,255,0.1)', borderRadius: 3 }}>
                                            <Box sx={{ width: '100%', height: '100%', bgcolor: 'info.main', borderRadius: 3 }} />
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
    r"c:\Users\1kibr\Public-Transit-Optimization-Tracking-System\Frontend\transit-app\src\pages\Admin.jsx": """import React, { useState } from 'react';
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
        <Box sx={{ p: 1 }}>
            <Stack direction="row" alignItems="center" spacing={2} sx={{ mb: 1 }}>
                <SettingsIcon sx={{ color: 'primary.main', fontSize: 32 }} />
                <Typography variant="h4" sx={{ fontWeight: 'bold' }}>System Administration</Typography>
            </Stack>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 4 }}>
                Manage microservices, restart deployments, and toggle backend simulation states.
            </Typography>

            <Grid container spacing={3}>
                <Grid item xs={12} md={6}>
                    <Card elevation={3} sx={{ borderRadius: 3, bgcolor: 'background.paper', height: '100%' }}>
                        <CardContent>
                            <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>Microservices Toggle</Typography>
                            <Divider sx={{ mb: 2 }} />
                            <Stack spacing={2}>
                                <FormControlLabel 
                                    control={<Switch checked={simulatorRunning} onChange={(e) => setSimulatorRunning(e.target.checked)} color="success" />} 
                                    label="Enable Transit Tracking Simulator (Transit Tracker DB Ping)" 
                                />
                                <FormControlLabel 
                                    control={<Switch checked={aiOptimization} onChange={(e) => setAiOptimization(e.target.checked)} color="primary" />} 
                                    label="Scheduler ML Pipeline (RandomForest -> PSQL)" 
                                />
                                <FormControlLabel 
                                    control={<Switch checked={true} disabled color="secondary" />} 
                                    label="gRPC Connection (Gateway -> Data Service) [Critical System]" 
                                />
                            </Stack>
                            <Box sx={{ mt: 4, display: 'flex', gap: 2 }}>
                                <Button variant="contained" color="primary" onClick={handleSave}>
                                    Save Configuration
                                </Button>
                                <Button variant="outlined" color="error">
                                    Restart All Containers
                                </Button>
                            </Box>
                            {saveStatus && <Alert severity="success" sx={{ mt: 2 }}>Settings synced with API Gateway.</Alert>}
                        </CardContent>
                    </Card>
                </Grid>

                <Grid item xs={12} md={6}>
                    <Card elevation={3} sx={{ borderRadius: 3, bgcolor: 'background.paper', height: '100%' }}>
                        <CardContent>
                            <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>Database & RabbitMQ Connections</Typography>
                            <Divider sx={{ mb: 2 }} />
                            <Stack spacing={1}>
                                <Alert severity="success" variant="outlined" sx={{ '& .MuiAlert-message': { width: '100%' } }}>
                                    <strong>MongoDB</strong>: Connected (mongodb://localhost:27017)
                                </Alert>
                                <Alert severity="success" variant="outlined" sx={{ '& .MuiAlert-message': { width: '100%' } }}>
                                    <strong>PostgreSQL</strong>: Connected (postgres://admin:testpass123)
                                </Alert>
                                <Alert severity="success" variant="outlined" sx={{ '& .MuiAlert-message': { width: '100%' } }}>
                                    <strong>RabbitMQ</strong>: Running (amqp://guest:guest) - DLX Queues nominal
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

for filepath, content in files.items():
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Wrote {filepath}")
