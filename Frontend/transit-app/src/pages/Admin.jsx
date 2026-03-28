import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
//import { getSchedule } from '../requests/requests'    // Uncomment when schedule fetching is implemented
//import { postSchedule } from '../requests/requests'   // Uncomment when schedule updating is implemented
import { getHistorical } from '../requests/requests'    // Comment out when historical fetching is not needed



export function Admin() {

    // Get today's date in YYYY-MM-DD format for default date filters
    const todaysDate = useMemo(() => {
        const today = new Date()
        return today.toISOString().split('T')[0]
        }, []) //

    // Initialize states for route and date filters
    const [filters, setFilters] = useState({
        route: '',
        startDate: todaysDate,
        endDate: todaysDate,
        })

    // Fetches historical data (filtered by route and date range)
    const getData = useQuery({
        queryKey: ['historical', filters.route],
        queryFn: () => getHistorical(filters),
        })

    // Gets the data rows to display in the table
    const getRows = useMemo(() => {

        // If the API returns an array directly, use it
        if (Array.isArray(getData.data)) {
            return getData.data
        }

        // If the API returns an object with a 'data' array, use that
        if (Array.isArray(getData.data?.data)) {
            return getData.data.data
        }

        // If the data format is unexpected, return an empty array
        return []
    }, [getData.data]) // Recompute rows only when the fetched data changes

    // HTML rendering logic
    const page = (
        <section className="panel-grid">
        <div className="panel">
            <h2>Admin Adjustments</h2>
            <p className="muted">Manage and adjust schedules for vehicles and routes.</p>

            <div className="controls">
            <label>
                Route
                <input
                value={filters.route}
                placeholder="Example: 501"
                onChange={(event) => setFilters((prev) => ({ ...prev, route: event.target.value }))}
                />
            </label>
            <label>
                Start Date
                <input
                type="date"
                value={filters.startDate}
                onChange={(event) => setFilters((prev) => ({ ...prev, startDate: event.target.value }))}
                />
            </label>
            <label>
                End Date
                <input
                type="date"
                value={filters.endDate}
                onChange={(event) => setFilters((prev) => ({ ...prev, endDate: event.target.value }))}
                />
            </label>
            </div>

            {getData.isLoading && <p>Loading data...</p>}
            {getData.isError && <p className="error">Error loading data.</p>}

            <div className="table-wrap">
            <table>
                <thead>
                <tr>
                    <th>Timestamp</th>
                    <th>Vehicle</th>
                    <th>Route</th>
                    <th>Status</th>
                    <th>Speed (km/h)</th>
                    <th>Latitude</th>
                    <th>Longitude</th>
                </tr>
                </thead>
                <tbody>
                {getRows.length === 0 && !getData.isLoading ? (
                    <tr>
                    <td colSpan="7">No records found for current filters.</td>
                    </tr>
                ) : (
                    getRows.map((record, index) => (
                    <tr key={record.id ?? index}>
                        <td>{record.timestamp ?? record.updated_at ?? '-'}</td>
                        <td>{record.vehicle_label ?? record.vehicle_id ?? '-'}</td>
                        <td>{record.route ?? record.route_id ?? '-'}</td>
                        <td>
                        <span className={`status-pill status-${record.status ?? 'offline'}`}> //
                            {record.status ?? 'offline'}
                        </span>
                        </td>
                        <td>{record.speed ?? '-'}</td>
                        <td>{record.lat ?? '-'}</td>
                        <td>{record.lon ?? '-'}</td>
                    </tr>
                    ))
                )}
                </tbody>
            </table>
            </div>
        </div>
        </section>
        )

return page
}