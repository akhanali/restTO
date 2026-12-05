
import { useEffect, useMemo } from "react";

import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Popup,
  useMap,
  useMapEvents
} from "react-leaflet";

import "leaflet/dist/leaflet.css";

import type { Bench } from "../types/bench";
import type { Location, NearbyBench } from "../utils/geo";

interface MapViewProps {
  benches: Bench[];
  selectedLocation: Location | null;
  nearestBenches: NearbyBench[];
  onSelectLocation: (location: Location) => void;
}

// Listen for clicks anywhere on the map.
function MapClickHandler({
  onSelectLocation
}: {
  onSelectLocation: (location: Location) => void;
}) {
  useMapEvents({
    click(event) {
      onSelectLocation({
        latitude: event.latlng.lat,
        longitude: event.latlng.lng
      });
    }
  });

  return null;
}

// Recalculate map dimensions if its container changes size.
function MapResizeHandler() {
  const map = useMap();

  useEffect(() => {
    const observer = new ResizeObserver(() => {
      map.invalidateSize({ pan: false });
    });

    observer.observe(map.getContainer());

    map.invalidateSize({ pan: false });

    return () => {
      observer.disconnect();
    };
  }, [map]);

  return null;
}

function MapView({
  benches,
  selectedLocation,
  nearestBenches,
  onSelectLocation
}: MapViewProps) {
  const torontoCenter: [number, number] = [
    43.6532,
    -79.3832
  ];

  const nearestIds = useMemo(() => {
    return new Set(
      nearestBenches.map((result) => result.bench.id)
    );
  }, [nearestBenches]);

  return (
    <div className="map-view">
      <MapContainer
        center={torontoCenter}
        zoom={13}
        scrollWheelZoom={true}
        style={{ height: "100%", width: "100%" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <MapClickHandler onSelectLocation={onSelectLocation} />
        <MapResizeHandler />

        {benches.map((bench) => {
          const isNearby = nearestIds.has(bench.id);

          return (
            <CircleMarker
              key={bench.id}
              center={[bench.latitude, bench.longitude]}
              radius={isNearby ? 7 : 3}
              pathOptions={{
                color: isNearby ? "#c96d18" : "#247a55",
                fillColor: isNearby ? "#f59e0b" : "#3fa879",
                fillOpacity: 0.8
              }}
            >
              <Popup>
                <strong>Public Bench</strong>
                <p>{bench.address}</p>
              </Popup>
            </CircleMarker>
          );
        })}

        {selectedLocation && (
          <CircleMarker
            center={[
              selectedLocation.latitude,
              selectedLocation.longitude
            ]}
            radius={9}
            pathOptions={{
              color: "#1d4ed8",
              fillColor: "#3b82f6",
              fillOpacity: 1
            }}
          >
            <Popup>Your selected location</Popup>
          </CircleMarker>
        )}
      </MapContainer>
    </div>
  );
}

export default MapView;
