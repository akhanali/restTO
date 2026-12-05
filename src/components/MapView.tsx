
import { useEffect, useMemo, useState } from "react";
import { popup } from "leaflet";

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
    focusRequest: {
        bench: Bench;
        requestId: number;
    } | null;
    onSelectLocation: (location: Location) => void;
}

// Handle clicks on the map.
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

// Fix map sizing when the container changes.
function MapResizeHandler() {
    const map = useMap();

    useEffect(() => {
        const observer = new ResizeObserver(() => {
            map.invalidateSize({ pan: false });
        });

        observer.observe(map.getContainer());
        map.invalidateSize({ pan: false });

        return () => observer.disconnect();
    }, [map]);

    return null;
}

interface BenchMarkersProps {
    benches: Bench[];
    nearestBenches: NearbyBench[];
}

// Display benches within the visible map area.
function BenchMarkers({
    benches,
    nearestBenches
}: BenchMarkersProps) {
    const map = useMap();

    const [view, setView] = useState(() => ({
        zoom: map.getZoom(),
        bounds: map.getBounds()
    }));

    // Update when the user moves or zooms the map.
    useMapEvents({
        moveend() {
            setView({
                zoom: map.getZoom(),
                bounds: map.getBounds()
            });
        },
        zoomend() {
            setView({
                zoom: map.getZoom(),
                bounds: map.getBounds()
            });
        }
    });

    const nearestIds = useMemo(() => {
        return new Set(
            nearestBenches.map((result) => result.bench.id)
        );
    }, [nearestBenches]);

    const visibleBenches = useMemo(() => {
        return benches.filter((bench) => {
            // Keep nearby results visible at any zoom.
            if (nearestIds.has(bench.id)) {
                return true;
            }

            // Hide ordinary markers when zoomed far out.
            if (view.zoom < 12) {
                return false;
            }

            return view.bounds.contains([
                bench.latitude,
                bench.longitude
            ]);
        });
    }, [benches, nearestIds, view]);

    return (
        <>
            {visibleBenches.map((bench) => {
                const isNearby = nearestIds.has(bench.id);

                return (
                    <CircleMarker
                        key={bench.id}
                        center={[bench.latitude, bench.longitude]}
                        radius={isNearby ? 8 : 4}
                        bubblingMouseEvents={false}
                        pathOptions={{
                            color: isNearby ? "#b86e16" : "#287a59",
                            fillColor: isNearby ? "#f5a623" : "#49a77c",
                            fillOpacity: isNearby ? 1 : 0.65,
                            weight: isNearby ? 2 : 1
                        }}
                    >
                        <Popup>
                            <strong>{bench.address}</strong>
                            <p>Public street bench</p>
                            <small>City record: Existing</small>
                        </Popup>
                    </CircleMarker>
                );
            })}
        </>
    );
}


function MapFocusHandler({
    location
}: {
    location: Location | null;
}) {
    const map = useMap();

    useEffect(() => {
        if (!location) {
            return;
        }

        map.flyTo(
            [location.latitude, location.longitude],
            Math.max(map.getZoom(), 15),
            {
                duration: 0.8
            }
        );
    }, [location, map]);

    return null;
}



interface FocusBenchHandlerProps {
    focusRequest: {
        bench: Bench;
        requestId: number;
    } | null;
}

function FocusBenchHandler({
    focusRequest
}: FocusBenchHandlerProps) {
    const map = useMap();

    useEffect(() => {
        if (!focusRequest) {
            return;
        }

        const bench = focusRequest.bench;

        const position: [number, number] = [
            bench.latitude,
            bench.longitude
        ];

        // Move the map to the selected bench.
        map.flyTo(
            position,
            Math.max(map.getZoom(), 16),
            { duration: 0.7 }
        );

        // Build popup content safely.
        const content = document.createElement("div");

        const title = document.createElement("strong");
        title.textContent = bench.address;

        const description = document.createElement("p");
        description.textContent = "Public street bench";

        content.append(title, description);

        // Display its information on the map.
        const benchPopup = popup({ autoPan: false })
            .setLatLng(position)
            .setContent(content);

        benchPopup.openOn(map);

        return () => {
            map.closePopup(benchPopup);
        };
    }, [focusRequest, map]);

    return null;
}


function MapView({
    benches,
    selectedLocation,
    nearestBenches,
    focusRequest,
    onSelectLocation
}: MapViewProps) {
    const torontoCenter: [number, number] = [
        43.6532,
        -79.3832
    ];

    return (
        <div
            className="map-view"
            style={{ width: "100%", height: "100%" }}
        >
            <MapContainer
                center={torontoCenter}
                zoom={13}
                scrollWheelZoom={true}
                style={{ width: "100%", height: "100%" }}
            >
                <TileLayer
                    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                    url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
                />

                <MapClickHandler
                    onSelectLocation={onSelectLocation}
                />

                <MapResizeHandler />

                <MapFocusHandler location={selectedLocation} />
                <FocusBenchHandler focusRequest={focusRequest} />

                <BenchMarkers
                    benches={benches}
                    nearestBenches={nearestBenches}
                />

                {selectedLocation && (
                    <CircleMarker
                        center={[
                            selectedLocation.latitude,
                            selectedLocation.longitude
                        ]}
                        radius={10}
                        bubblingMouseEvents={false}
                        pathOptions={{
                            color: "#1d4ed8",
                            fillColor: "#3b82f6",
                            fillOpacity: 1,
                            weight: 2
                        }}
                    >
                        <Popup>Selected starting location</Popup>
                    </CircleMarker>
                )}
            </MapContainer>
        </div>
    );
}

export default MapView;
