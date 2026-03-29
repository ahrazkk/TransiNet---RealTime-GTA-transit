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
