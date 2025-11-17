export enum TravelStage {
  PRE_TRAVEL = 'pre_travel',
  IN_TRAVEL = 'in_travel',
  POST_TRAVEL = 'post_travel',
}

export enum OvercrowdingLevel {
  VERY_LOW = 'very_low',
  LOW = 'low',
  MODERATE = 'moderate',
  HIGH = 'high',
  VERY_HIGH = 'very_high',
}

export interface DataSource {
  id: string;
  name: string;
  weight: number;
  status: string;
}

export interface Recommendation {
  type: string;
  message: string;
  priority: 'high' | 'medium' | 'low';
}

export interface OvercrowdingIndicator {
  location_id: string;
  travel_stage: TravelStage;
  timestamp: string;
  indicator: OvercrowdingLevel | null;
  confidence: number;
  updated_at: string;
  next_update: string;
  sources: Record<string, any>;
  recommendations: Recommendation[];
  metadata: {
    cache_ttl_minutes: number;
    data_sources_used: string[];
    [key: string]: any;
  };
}

export interface BatchIndicatorRequest {
  location_ids: string[];
  travel_stage?: TravelStage;
  date_range?: [string, string];
  include_sources?: boolean;
}

export interface BatchIndicatorResponse {
  indicators: OvercrowdingIndicator[];
  requested_at: string;
}

export interface DestinationType {
  id: string;
  name: string;
  description: string;
}

export interface Destination {
  id: string;
  name: string;
  description: string;
  location: {
    lat: number;
    lng: number;
    address: string;
    city: string;
    country: string;
  };
  types: string[];
  capacity?: number;
  popularity: number;
  images: string[];
  last_updated: string;
  place_id?: string;  // Google Maps place ID
  google_maps_url?: string;
}

export interface DestinationSearch {
  query: string;
  limit?: number;
  types?: string[];
  location?: {
    lat: number;
    lng: number;
    radius?: number; // in meters
  };
}

export interface ApiError {
  message: string;
  status?: number;
  details?: any;
  code?: string;
}
