import React from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Fix for default marker icons in Next.js/React
const DefaultIcon = L.icon({
  iconUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon.png',
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon-2x.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  tooltipAnchor: [16, -28],
  shadowSize: [41, 41]
});

interface LocationMapProps {
  position: [number, number];
  zoom?: number;
  markers?: Array<{
    position: [number, number];
    title: string;
    description?: string;
    crowdLevel?: 'low' | 'medium' | 'high';
  }>;
  className?: string;
}

const ChangeView = ({ center, zoom }: { center: [number, number]; zoom: number }) => {
  const map = useMap();
  map.setView(center, zoom);
  return null;
};

export const LocationMap: React.FC<LocationMapProps> = ({
  position,
  zoom = 13,
  markers = [],
  className = 'h-64 w-full rounded-lg z-0'
}) => {
  // Set default marker if none provided
  const displayMarkers = markers.length > 0 ? markers : [{ position, title: 'Selected Location' }];

  // Get bounds to fit all markers
  const bounds = L.latLngBounds(
    displayMarkers.map(marker => marker.position)
  );

  return (
    <MapContainer
      center={position}
      zoom={zoom}
      scrollWheelZoom={false}
      className={className}
      bounds={displayMarkers.length > 1 ? bounds : undefined}
    >
      <ChangeView center={position} zoom={zoom} />
      <TileLayer
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      />
      {displayMarkers.map((marker, index) => (
        <Marker 
          key={index} 
          position={marker.position}
          icon={DefaultIcon}
        >
          <Popup>
            <div className="text-sm">
              <h3 className="font-semibold">{marker.title}</h3>
              {marker.description && <p>{marker.description}</p>}
              {marker.crowdLevel && (
                <p className={`mt-1 inline-block px-2 py-1 rounded text-xs ${
                  marker.crowdLevel === 'high' ? 'bg-red-100 text-red-800' :
                  marker.crowdLevel === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                  'bg-green-100 text-green-800'
                }`}>
                  {marker.crowdLevel.charAt(0).toUpperCase() + marker.crowdLevel.slice(1)} Crowd
                </p>
              )}
            </div>
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  );
};

export default LocationMap;
