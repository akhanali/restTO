
import { useEffect, useState } from "react";
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Popup
} from "react-leaflet";

import "leaflet/dist/leaflet.css";

import { getBenches } from "../services/benchService";
import type { Bench } from "../types/bench";

function MapView() {
  const [benches, setBenches] = useState<Bench[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const torontoCenter: [number, number] = [43.6532, -79.3832];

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
            err instanceof Error ? err.message : "Something went wrong"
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

  return (
    <div style={{ height: "100%", position: "relative" }}>
      <div
        style={{
          position: "absolute",
          top: 10,
          right: 10,
          zIndex: 1000,
          padding: 10,
          background: "white",
          borderRadius: 6
        }}
      >
        {loading && "Loading benches..."}
        {error && `Error: ${error}`}
        {!loading && !error && `${benches.length} benches loaded`}
      </div>

      <MapContainer
        center={torontoCenter}
        zoom={13}
        style={{ height: "100%", width: "100%" }}
      >
        <TileLayer
          attribution='&copy; OpenStreetMap contributors'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {benches.map((bench, index) => (
          <CircleMarker
            key={`${bench.id}-${index}`}
            center={[bench.latitude, bench.longitude]}
            radius={5}
          >
            <Popup>
              <strong>Public Bench</strong>
              <p>{bench.address}</p>
              {bench.status && <p>Status: {bench.status}</p>}
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
}

export default MapView;
