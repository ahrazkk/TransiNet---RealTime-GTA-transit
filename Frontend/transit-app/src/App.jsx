import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useLocation, useNavigate } from 'react-router-dom';
import { ThemeProvider, createTheme, CssBaseline, Box, Drawer, AppBar, Toolbar, List, Typography, ListItem, ListItemButton, ListItemIcon, ListItemText } from '@mui/material';
import MapIcon from '@mui/icons-material/Map';
import HistoryIcon from '@mui/icons-material/History';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import SettingsIcon from '@mui/icons-material/Settings';
import AltRouteIcon from '@mui/icons-material/AltRoute';
import InsightsIcon from '@mui/icons-material/Insights';
import CompareArrowsIcon from '@mui/icons-material/CompareArrows';
import DirectionsTransitIcon from '@mui/icons-material/DirectionsTransit';

import { Map } from './pages/Map';
import { Historical } from './pages/Historical';
import { Trends } from './pages/Trends';
import { Admin } from './pages/Admin';
import { Landing } from './pages/Landing';
import { RouteExplorer } from './pages/RouteExplorer';
import { Analytics } from './pages/Analytics';
import { Compare } from './pages/Compare';

const theme = createTheme({
  typography: {
    fontFamily: '"Inter", -apple-system, sans-serif',
    fontSize: 13,
    h1: { fontWeight: 700, letterSpacing: '-0.02em' },
    h2: { fontWeight: 700, letterSpacing: '-0.02em' },
    h3: { fontWeight: 700, letterSpacing: '-0.02em' },
    h4: { fontWeight: 700, letterSpacing: '-0.01em' },
    h5: { fontWeight: 600 },
    h6: { fontWeight: 600 },
    body2: { color: '#A1A1AA' },
    caption: { color: '#71717A', fontWeight: 500, letterSpacing: '0.05em', textTransform: 'uppercase', fontSize: '0.7rem' },
  },
  palette: {
    mode: 'dark',
    primary: { main: '#3B82F6' },
    secondary: { main: '#A1A1AA' },
    background: { default: '#09090B', paper: '#111113' },
    text: { primary: '#FAFAFA', secondary: '#A1A1AA' },
    divider: '#27272A',
    success: { main: '#22C55E' },
    error: { main: '#EF4444' },
    warning: { main: '#EAB308' },
  },
  shape: { borderRadius: 2 },
  components: {
    MuiCard: { styleOverrides: { root: { backgroundImage: 'none', border: '1px solid #27272A', boxShadow: 'none' } } },
    MuiPaper: { styleOverrides: { root: { backgroundImage: 'none' } } },
    MuiButton: { styleOverrides: { root: { textTransform: 'none', fontWeight: 600, borderRadius: 2 } } },
    MuiChip: { styleOverrides: { root: { borderRadius: 2, fontWeight: 600, fontSize: '0.75rem' } } },
    MuiTableCell: { styleOverrides: { root: { borderColor: '#27272A' } } },
    MuiDivider: { styleOverrides: { root: { borderColor: '#27272A' } } },
  },
});

const W = 220;

const items = [
  { text: 'Tracking', icon: <MapIcon sx={{ fontSize: 18 }} />, path: '/map' },
  { text: 'Routes', icon: <AltRouteIcon sx={{ fontSize: 18 }} />, path: '/routes' },
  { text: 'Analytics', icon: <InsightsIcon sx={{ fontSize: 18 }} />, path: '/analytics' },
  { text: 'Compare', icon: <CompareArrowsIcon sx={{ fontSize: 18 }} />, path: '/compare' },
  { text: 'Predictions', icon: <TrendingUpIcon sx={{ fontSize: 18 }} />, path: '/trends' },
  { text: 'Logs', icon: <HistoryIcon sx={{ fontSize: 18 }} />, path: '/historical' },
  { text: 'System', icon: <SettingsIcon sx={{ fontSize: 18 }} />, path: '/admin' },
];

function Nav() {
  const loc = useLocation();
  return (
    <List sx={{ px: 1, mt: 1 }}>
      {items.map(it => {
        const active = loc.pathname === it.path;
        return (
          <ListItem key={it.text} disablePadding sx={{ mb: 0.25 }}>
            <ListItemButton component={Link} to={it.path} sx={{
              py: 0.75, px: 1.5, borderRadius: 0,
              bgcolor: active ? '#3B82F610' : 'transparent',
              borderLeft: active ? '2px solid #3B82F6' : '2px solid transparent',
              '&:hover': { bgcolor: '#1A1A1F' },
            }}>
              <ListItemIcon sx={{ minWidth: 28, color: active ? '#3B82F6' : '#71717A' }}>{it.icon}</ListItemIcon>
              <ListItemText primary={it.text} sx={{ '& .MuiTypography-root': { fontSize: '0.8rem', fontWeight: active ? 600 : 400, color: active ? '#FAFAFA' : '#A1A1AA' } }} />
            </ListItemButton>
          </ListItem>
        );
      })}
    </List>
  );
}

function Shell() {
  const loc = useLocation();
  const nav = useNavigate();
  const isLanding = loc.pathname === '/';

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      {!isLanding && (
        <Drawer variant="permanent" sx={{
          width: W, flexShrink: 0,
          '& .MuiDrawer-paper': { width: W, bgcolor: '#111113', borderRight: '1px solid #27272A', borderRadius: 0 },
        }}>
          <Box sx={{ p: 2, display: 'flex', alignItems: 'center', gap: 1, cursor: 'pointer', borderBottom: '1px solid #27272A', pb: 2 }} onClick={() => nav('/')}>
            <DirectionsTransitIcon sx={{ fontSize: 20, color: '#3B82F6' }} />
            <Typography sx={{ fontWeight: 700, fontSize: '0.9rem', color: '#FAFAFA', letterSpacing: '-0.01em' }}>
              TransitNet
            </Typography>
            <Typography sx={{ fontSize: '0.6rem', color: '#71717A', fontWeight: 500, ml: 'auto', fontFamily: 'var(--mono)' }}>v2.0</Typography>
          </Box>
          <Nav />
          <Box sx={{ mt: 'auto', p: 2, borderTop: '1px solid #27272A' }}>
            <Typography sx={{ fontSize: '0.65rem', color: '#3F3F46', fontFamily: 'var(--mono)' }}>MICROSERVICES ARCH</Typography>
          </Box>
        </Drawer>
      )}

      {!isLanding && (
        <AppBar position="fixed" elevation={0} sx={{
          width: `calc(100% - ${W}px)`, ml: `${W}px`,
          bgcolor: '#111113', borderBottom: '1px solid #27272A', borderRadius: 0,
        }}>
          <Toolbar variant="dense" sx={{ minHeight: 40 }}>
            <Box sx={{ flexGrow: 1 }} />
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Box sx={{ width: 6, height: 6, borderRadius: 0, bgcolor: '#22C55E' }} />
              <Typography sx={{ fontSize: '0.7rem', color: '#A1A1AA', fontFamily: 'var(--mono)' }}>SYSTEM ONLINE</Typography>
            </Box>
          </Toolbar>
        </AppBar>
      )}

      <Box component="main" sx={{
        flexGrow: 1, bgcolor: '#09090B',
        p: isLanding ? 0 : 2.5,
        pt: isLanding ? 0 : 8,
        minHeight: '100vh',
      }}>
        <Routes location={loc}>
          <Route path="/" element={<Landing />} />
          <Route path="/map" element={<Map />} />
          <Route path="/historical" element={<Historical />} />
          <Route path="/trends" element={<Trends />} />
          <Route path="/routes" element={<RouteExplorer />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/compare" element={<Compare />} />
          <Route path="/admin" element={<Admin />} />
        </Routes>
      </Box>
    </Box>
  );
}

export default function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Router><Shell /></Router>
    </ThemeProvider>
  );
}
