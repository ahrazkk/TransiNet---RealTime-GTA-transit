import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

export const req = axios.create({ baseURL: BASE_URL, timeout: 10000 })

export async function getHistorical(filters, page = 1, limit = 50) {
    const response = await req.get('/historical/', { params: { filters: JSON.stringify(filters), page, limit } })
    return response.data
}

export async function getVehicleHistory(vehicleId, limit = 80) {
    const response = await req.get('/historical/', { params: { filters: JSON.stringify({ vehicle_id: vehicleId }), page: 1, limit } })
    return response.data
}

export async function getPredictions() {
    const response = await req.get('/predictions/')
    return response.data
}

export async function getHealth() {
    const response = await req.get('/health/')
    return response.data
}

export async function getStats() {
    const response = await req.get('/stats/')
    return response.data
}

export async function getRoutes() {
    const response = await req.get('/routes/')
    return response.data
}

export async function getRouteShape(routeId) {
    const response = await req.get(`/routes/${routeId}/shape`)
    return response.data
}

export async function getRouteAnalytics(routeId, days = 7) {
    const response = await req.get(`/routes/${routeId}/analytics`, { params: { days } })
    return response.data
}

export async function getAnalyticsOverview(days = 7) {
    const response = await req.get('/analytics/overview', { params: { days } })
    return response.data
}

export async function getHeatmapData(hours = 6) {
    const response = await req.get('/heatmap/', { params: { hours } })
    return response.data
}

export async function getAlerts() {
    const response = await req.get('/alerts/')
    return response.data
}

export async function getAllRouteShapes() {
    const response = await req.get('/routes/shapes/all')
    return response.data
}
