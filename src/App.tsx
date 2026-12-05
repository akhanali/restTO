
import { useEffect, useMemo, useState } from "react";

import MapView from "./components/MapView";
import Sidebar from "./components/Sidebar";

import { getBenches } from "./services/benchService";
import { findNearestBenches } from "./utils/geo";

import type { Bench } from "./types/bench";
import type { Location } from "./utils/geo";

import "./App.css";

function App() {
  const [benches, setBenches] = useState<Bench[]>([]);
  const [selectedLocation, setSelectedLocation] =
    useState<Location | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Load the official bench dataset.
  useEffect(() => {
    let cancelled = false;

    async function loadBenches() {
      try {
        const result = await getBenches();

        if (!cancelled) {
          setBenches(result);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load benches"
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadBenches();

    return () => {
      cancelled = true;
    };
  }, []);

  // Recalculate only when the location or bench data changes.
  const nearestBenches = useMemo(() => {
    if (!selectedLocation) {
      return [];
    }

    return findNearestBenches(
      selectedLocation,
      benches,
      5
    );
  }, [selectedLocation, benches]);

  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <h1>RestTO</h1>
          <p>Find your place to rest in Toronto.</p>
        </div>

        <span className="header-label">Explore Toronto</span>
      </header>

      <main className="explore-layout">
        <Sidebar
          benchCount={benches.length}
          selectedLocation={selectedLocation}
          nearestBenches={nearestBenches}
          loading={loading}
          error={error}
          onClearSelection={() => setSelectedLocation(null)}
        />

        <section className="map-panel" aria-label="Toronto bench map">
          <MapView
            benches={benches}
            selectedLocation={selectedLocation}
            nearestBenches={nearestBenches}
            onSelectLocation={setSelectedLocation}
          />
        </section>
      </main>
    </div>
  );
}

export default App;
