import axios from 'axios'

// Base URL for the backend API
const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/requests'

export const req = axios.create({
    baseURL: BASE_URL,
    timeout: 10000, // 10 second timeout for all requests
})

// Fetches historical data based on provided filters
export async function getHistorical(filters)
{
    try
    {
        // Send a GET request to the /historical/ endpoint with filters as query parameters
        const response = await req.get('/historical/', { params: { filters: JSON.stringify(filters)} })
        return response.data
    }
    catch (error)
    {
        console.error('Error fetching historical data:', error)
        throw error
    }
}