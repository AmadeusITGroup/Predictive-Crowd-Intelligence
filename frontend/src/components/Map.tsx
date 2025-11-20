import 'leaflet/dist/leaflet.css';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import type { LatLngExpression } from 'leaflet';
import { useEffect } from 'react';

// Fix for default marker icon issue with webpack
import icon from 'leaflet/dist/images/marker-icon.png';
import iconShadow from 'leaflet/dist/images/marker-shadow.png';

const DefaultIcon: L.Icon = L.icon({
    iconUrl: icon,
    shadowUrl: iconShadow,
    iconSize: [25, 41],
    iconAnchor: [12, 41],
    popupAnchor: [1, -34],
});

L.Marker.prototype.options.icon = DefaultIcon;

interface MapProps {
  lat: number;
  lng: number;
  locationName: string;
}

// Component to handle map view updates
const MapViewUpdater = ({ lat, lng }: { lat: number; lng: number }) => {
  const map = useMap();
  
  useEffect(() => {
    if (typeof lat === 'number' && typeof lng === 'number') {
      map.setView([lat, lng], 13);
    }
  }, [lat, lng, map]);
  
  return null;
};

const MapComponent = ({ lat, lng, locationName }: MapProps) => {
  // Don't render the map if coordinates are invalid or not provided
  if (typeof lat !== 'number' || typeof lng !== 'number') {
    return null; 
  }
  
  const position: LatLngExpression = [lat, lng];

  return (
    <MapContainer 
      center={position} 
      zoom={13} 
      scrollWheelZoom={false} 
      style={{ height: '400px', width: '100%', borderRadius: '8px' }}
    >
      <MapViewUpdater lat={lat} lng={lng} />
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <Marker position={position}>
        <Popup>
          {locationName}
        </Popup>
      </Marker>
    </MapContainer>
  );
};

export default MapComponent;
