import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
//import { getSchedule } from '../requests/requests'    // Uncomment when schedule fetching is implemented




export function Map() {

    // Initialize states for route and date filters
        const [filters, setFilters] = useState({
            route: '',
            })

    // HTML rendering logic
    const page = (
        <section className="panel-grid">
        <div className="panel">
            <h2>Realtime Route Map</h2>
            <p className="muted">View the real-time locations and statuses of vehicles on selected routes.</p>

            <div className="controls">
            <label>
                Route
                <input
                value={filters.route}
                placeholder="Example: 501"
                onChange={(event) => setFilters((prev) => ({ ...prev, route: event.target.value }))}
                />
            </label>
            </div>

        </div>
        </section>
        )

return page
}