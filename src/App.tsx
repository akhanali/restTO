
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

  const [locationLoading, setLocationLoading] = useState(false);
  const [locationError, setLocationError] = useState<string | null>(null);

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

  const nearestBenches = useMemo(() => {
    if (!selectedLocation) {
      return [];
    }

    return findNearestBenches(selectedLocation, benches, 5);
  }, [selectedLocation, benches]);

  function handleSelectLocation(location: Location) {
    setSelectedLocation(location);
    setLocationError(null);
  }

  function handleUseMyLocation() {
    if (!navigator.geolocation) {
      setLocationError("Geolocation is not supported by your browser.");
      return;
    }

    setLocationLoading(true);
    setLocationError(null);

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const location: Location = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude
        };

        setSelectedLocation(location);
        setLocationLoading(false);
      },
      (err) => {
        if (err.code === 1) {
          setLocationError("Location permission was denied.");
        } else if (err.code === 2) {
          setLocationError("Your location could not be determined.");
        } else {
          setLocationError("Location request timed out.");
        }

        setLocationLoading(false);
      },
      {
        enableHighAccuracy: false,
        timeout: 10000,
        maximumAge: 60000
      }
    );
  }

  const [focusRequest, setFocusRequest] = useState<{
    bench: Bench;
    requestId: number;
  } | null>(null);

  function handleFocusBench(bench: Bench) {
    setFocusRequest((previous) => ({
      bench,
      requestId: (previous?.requestId ?? 0) + 1
    }));
  }


  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <h1>RestTO</h1>
          <p>Find your place to rest in Toronto.</p>
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "12px"
          }}
        >
          {locationError && (
            <span role="alert" style={{ color: "#b91c1c" }}>
              {locationError}
            </span>
          )}

          <button
            type="button"
            className="clear-button"
            style={{ marginTop: 0 }}
            onClick={handleUseMyLocation}
            disabled={locationLoading}
          >
            {locationLoading ? "Locating..." : "Use My Location"}
          </button>
        </div>
      </header>

      <main className="explore-layout">
        <Sidebar
          benchCount={benches.length}
          selectedLocation={selectedLocation}
          nearestBenches={nearestBenches}
          loading={loading}
          error={error}
          onFocusBench={handleFocusBench}
          onClearSelection={() => setSelectedLocation(null)}
        />

        <section
          className="map-panel"
          aria-label="Toronto bench map"
        >
          <MapView
            benches={benches}
            selectedLocation={selectedLocation}
            nearestBenches={nearestBenches}
            focusRequest={focusRequest}
            onSelectLocation={handleSelectLocation}
          />
        </section>
      </main>
    </div>
  );
}

export default App;
