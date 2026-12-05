
import type { Location, NearbyBench } from "../utils/geo";

interface SidebarProps {
  benchCount: number;
  selectedLocation: Location | null;
  nearestBenches: NearbyBench[];
  loading: boolean;
  error: string | null;
  onClearSelection: () => void;
}

function Sidebar({
  benchCount,
  selectedLocation,
  nearestBenches,
  loading,
  error,
  onClearSelection
}: SidebarProps) {
  return (
    <aside className="sidebar">
      <h2>Find a place to rest</h2>

      <p className="sidebar-description">
        Click anywhere on the map to find the nearest public benches.
      </p>

      <div className="data-status">
        {loading && "Loading bench data..."}

        {error && `Error: ${error}`}

        {!loading && !error && (
          <span>{benchCount.toLocaleString()} benches recorded as existing</span>
        )}
      </div>

      <div className="location-card">
        <h3>Selected location</h3>

        {selectedLocation ? (
          <>
            <p>
              {selectedLocation.latitude.toFixed(5)},
              {" "}
              {selectedLocation.longitude.toFixed(5)}
            </p>

            <button
              className="clear-button"
              onClick={onClearSelection}
            >
              Clear location
            </button>
          </>
        ) : (
          <p>No location selected yet.</p>
        )}
      </div>

      <div className="results-section">
        <h3>Nearest benches</h3>

        {!selectedLocation && (
          <p className="empty-message">
            Select a point on the map to see nearby benches.
          </p>
        )}

        {selectedLocation && !loading && nearestBenches.length === 0 && (
          <p className="empty-message">
            No benches found.
          </p>
        )}

        {nearestBenches.length > 0 && (
          <ol className="bench-list">
            {nearestBenches.map((result) => (
              <li key={result.bench.id} className="bench-card">
                <div>
                  <strong>{result.bench.address}</strong>
                  <p>Public street bench</p>
                </div>

                <span className="distance">
                  {Math.round(result.distanceMeters)} m
                </span>
              </li>
            ))}
          </ol>
        )}

        {nearestBenches.length > 0 && (
          <p className="distance-note">
            Distances are approximate and measured in a
            straight line, not along walking routes.
          </p>
        )}
      </div>

      <p className="data-credit">
        Bench records: City of Toronto Open Data.
        Locations and availability are not independently verified.
      </p>
    </aside>
  );
}

export default Sidebar;
