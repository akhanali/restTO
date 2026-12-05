
import type { Location, NearbyBench } from "../utils/geo";
import type { Bench } from "../types/bench";

interface SidebarProps {
    benchCount: number;
    selectedLocation: Location | null;
    nearestBenches: NearbyBench[];
    loading: boolean;
    error: string | null;
    onFocusBench: (bench: Bench) => void;
    onClearSelection: () => void;
}

// Create a Google Maps walking-directions link.
function getDirectionsUrl(
    origin: Location,
    destination: Location
): string {
    const start = `${origin.latitude},${origin.longitude}`;
    const end = `${destination.latitude},${destination.longitude}`;

    return (
        "https://www.google.com/maps/dir/?api=1" +
        `&origin=${start}` +
        `&destination=${end}` +
        "&travelmode=walking"
    );
}

function Sidebar({
    benchCount,
    selectedLocation,
    nearestBenches,
    loading,
    error,
    onClearSelection,
    onFocusBench
}: SidebarProps) {
    return (
        <aside className="sidebar">
            <h2>Find a place to rest</h2>

            <p className="sidebar-description">
                Click anywhere on the map to discover nearby
                public benches in Toronto.
            </p>

            {/* Dataset loading status */}
            <div className="data-status" role="status">
                {loading && "Loading Toronto bench data..."}

                {!loading && error && (
                    <span>Unable to load benches: {error}</span>
                )}

                {!loading && !error && (
                    <span>
                        {benchCount.toLocaleString()} benches
                        recorded as existing
                    </span>
                )}
            </div>

            {/* Selected location */}
            <div className="location-card">
                <h3>Selected location</h3>

                {selectedLocation ? (
                    <>
                        <p>
                            {selectedLocation.latitude.toFixed(5)},{" "}
                            {selectedLocation.longitude.toFixed(5)}
                        </p>

                        <button
                            type="button"
                            className="clear-button"
                            onClick={onClearSelection}
                        >
                            Clear location
                        </button>
                    </>
                ) : (
                    <p>
                        No location selected.
                        Click anywhere on the map to begin.
                    </p>
                )}
            </div>

            {/* Nearest-bench results */}
            <section className="results-section">
                <h3>Nearest benches</h3>

                {!selectedLocation && (
                    <p className="empty-message">
                        Select a location to see the five closest
                        recorded benches.
                    </p>
                )}

                {selectedLocation && loading && (
                    <p className="empty-message">
                        Finding nearby benches...
                    </p>
                )}

                {selectedLocation && !loading && !error &&
                    nearestBenches.length === 0 && (
                        <p className="empty-message">
                            No benches found.
                        </p>
                    )}

                {selectedLocation && !loading && !error &&
                    nearestBenches.length > 0 && (
                        <>
                            <ol className="bench-list">
                                {nearestBenches.map((result) => {
                                    const bench = result.bench;

                                    const directionsUrl = getDirectionsUrl(
                                        selectedLocation,
                                        bench
                                    );

                                    return (
                                        <li
                                            key={bench.id}
                                            className="bench-card"
                                        >
                                            <div>
                                                <strong>{bench.address}</strong>

                                                <p>Public street bench</p>


                                                <button
                                                    type="button"
                                                    className="focus-bench-button"
                                                    onClick={() => onFocusBench(bench)}
                                                >
                                                    Show on map
                                                </button>

                                                <a
                                                    href={directionsUrl}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="directions-link"
                                                >
                                                    Walking directions ↗
                                                </a>
                                            </div>

                                            <span className="distance">
                                                {Math.round(
                                                    result.distanceMeters
                                                )} m
                                            </span>
                                        </li>
                                    );
                                })}
                            </ol>

                            <p className="distance-note">
                                Distances shown are straight-line
                                estimates, not walking distances.
                                Walking directions open in Google Maps.
                            </p>
                        </>
                    )}
            </section>

            {/* Data attribution */}
            <p className="data-credit">
                Bench data: City of Toronto Open Data.
                Locations and current availability have not
                been independently verified.
            </p>
        </aside>
    );
}

export default Sidebar;
