import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add a request interceptor to include auth token if available
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Add a response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      // Handle specific status codes
      if (error.response.status === 401) {
        // Handle unauthorized access
        console.error('Unauthorized access - please log in');
      } else if (error.response.status === 404) {
        console.error('The requested resource was not found');
      } else if (error.response.status >= 500) {
        console.error('Server error - please try again later');
      }
    } else if (error.request) {
      // The request was made but no response was received
      console.error('No response from server - please check your connection');
    } else {
      // Something happened in setting up the request
      console.error('Error setting up request:', error.message);
    }
    return Promise.reject(error);
  }
);

export interface OvercrowdingIndicator {
  location_id: string;
  location_name: string;
  latitude: number;
  longitude: number;
  crowd_level: string;
  last_updated: string;
  confidence: number;
  data_sources: string[];
  details: {
    population_density: string;
    tourist_activity: string;
    weather_conditions: string;
    events_count: number;
    transit_status: string;
    [key: string]: string | number;  // For additional dynamic fields
  };
  recommendations: string[];
  alternative_dates?: Array<{
    date: string;
    day_name: string;
    crowd_score: number;
    crowd_level: string;
    predicted_crowd_level?: string; // Legacy support
    recommendation: string;
    reason?: string; // Legacy support
  }>;
  metadata?: {
    [key: string]: string | number | boolean;  // For additional metadata
  };
  // Satellite CV factors
  factors?: {
    cv_factor: number;
    satellite_cv_analysis: {
      crowd_density: string;
      confidence: number;
      data_sources: string[];
    };
  };
  // Prediction-specific fields
  prediction_date?: string;
  is_prediction?: boolean;
}

export interface FuturePrediction {
  location_id: string;
  location_name: string;
  latitude: number;
  longitude: number;
  prediction_date: string;
  predicted_crowd_level: string;
  confidence: number;
  factors: {
    seasonal_factor: number;
    weather_factor: number;
    event_factor: number;
    day_factor: number;
    cv_factor?: number;
    satellite_cv_analysis?: {
      crowd_density: string;
      confidence: number;
      data_sources: string[];
    };
    [key: string]: string | number | boolean | string[] | object | undefined;
  };
  recommendations: string[];
  alternative_dates: Array<{
    date: string;
    day_name: string;
    crowd_score: number;
    crowd_level: string;
    predicted_crowd_level?: string; // Legacy support
    recommendation: string;
    reason?: string; // Legacy support
  }>;
  created_at: string;
  travel_stage: string;
}

// Mobile Congestion Interfaces
export interface MobileCongestionData {
  location_id: string;
  timestamp: string;
  mobile_congestion: {
    overall_congestion_level: string;
    congestion_score: number;
    active_connections: number;
    network_utilization: number;
    peak_usage_times: Array<{
      time: string;
      description: string;
    }>;
  };
  crowd_density_estimate: {
    crowd_level: string;
    density_score: number;
    estimated_people_count: number;
    confidence: number;
    methodology: string;
    factors: {
      network_utilization: string;
      congestion_pattern: string;
      peak_alignment: string;
    };
  };
  cell_tower_analysis: Array<{
    tower_id: string;
    location: { lat: number; lon: number };
    capacity: number;
    active_connections: number;
    utilization_percentage: number;
    congestion_level: string;
    signal_quality: number;
    data_throughput_mbps: number;
    latency_ms: number;
  }>;
  data_quality: {
    towers_analyzed: number;
    coverage_radius_km: number;
    confidence_score: number;
    data_freshness: string;
  };
}

// Travel Booking Interfaces
export interface BookingMetric {
  booking_type: string;
  total_bookings: number;
  capacity_percentage: number;
  availability_score: number;
  average_price_increase: number;
  booking_trend: string;
  data_source: string;
  last_updated: string;
}

export interface TravelBookingData {
  location_id: string;
  location_name: string;
  check_date: string;
  booking_metrics: BookingMetric[];
  overall_booking_pressure: number;
  crowd_level_indicator: string;
  insights: string[];
  recommendations: string[];
  data_freshness: string;
}

export const getOvercrowdingIndicator = async (location: string, includeSatelliteCV: boolean = true): Promise<OvercrowdingIndicator> => {
  try {
    console.log(`Fetching data for location: ${location}${includeSatelliteCV ? ' with satellite CV' : ''}`);
    const params = new URLSearchParams();
    if (includeSatelliteCV) {
      params.append('include_satellite_cv', 'true');
    }
    const url = `/v1/indicators/${encodeURIComponent(location)}${params.toString() ? '?' + params.toString() : ''}`;
    const response = await api.get(url);
    console.log('API Response:', response);
    
    // Transform the response data to match our frontend interface
    const data = response.data;
    
    // Try to get actual coordinates from the backend, fall back to defaults if not available
    let latitude = 48.8566;  // Default to Paris
    let longitude = 2.3522;  // Default to Paris
    
    // Check if the backend provided coordinates
    if (data.latitude && data.longitude) {
      latitude = data.latitude;
      longitude = data.longitude;
    } else {
      // If no coordinates from backend, try to get them based on location name
      console.warn(`No coordinates provided by backend for ${location}, using default Paris coordinates`);
    }
    
    const indicator: OvercrowdingIndicator = {
      location_id: data.location_id || location.toLowerCase(),
      location_name: data.location_name || location,
      latitude: latitude,
      longitude: longitude,
      crowd_level: data.crowd_level || 'medium',
      last_updated: data.last_updated || new Date().toISOString(),
      confidence: data.confidence || 0.7,
      data_sources: data.data_sources || ['local'],
      details: {
        population_density: data.details?.population_density || 'Medium',
        tourist_activity: 'Medium', // This field doesn't come from the API
        weather_conditions: data.details?.weather_condition || 'Clear',
        events_count: data.details?.upcoming_events || 0,
        transit_status: data.details?.transit_alerts > 0 ? 'Alerts' : 'Normal',
      },
      recommendations: data.recommendations || [
        `Consider visiting ${location} during off-peak hours`,
        'Check local events that might affect crowd levels',
        'Book accommodations in advance for better rates'
      ],
      alternative_dates: data.alternative_dates || [],
      factors: data.factors || undefined,
      metadata: data.metadata || {}
    };
    return indicator;
  } catch (error) {
    console.error('Error in getOvercrowdingIndicator:', error);
    // Return a default/error state that matches the interface
    return {
      location_id: location.toLowerCase(),
      location_name: location,
      latitude: 0,
      longitude: 0,
      crowd_level: 'unknown',
      last_updated: new Date().toISOString(),
      confidence: 0,
      data_sources: [],
      details: {
        population_density: 'Unknown',
        tourist_activity: 'Unknown',
        weather_conditions: 'Unknown',
        events_count: 0,
        transit_status: 'Unknown',
      },
      recommendations: ['Failed to fetch data. Please try again.'],
      alternative_dates: [],
      metadata: { error: true }
    };
  }
};

export const getPopularCities = async (): Promise<string[]> => {
  try {
    const response = await api.get<string[]>('/v1/destinations/popular');
    return response.data;
  } catch (error) {
    console.error('Failed to fetch popular cities:', error);
    return []; // Return empty array on error to prevent UI crash
  }
};

export const getBatchOvercrowdingIndicators = async (locations: string[]) => {
  try {
    const response = await api.post('/v2/indicators/batch', { location_ids: locations });
    return response.data;
  } catch (error) {
    console.error('Error fetching batch indicators:', error);
    throw error;
  }
};

export const getAvailableDataSources = async () => {
  try {
    const response = await api.get('/v2/indicators/sources');
    return response.data;
  } catch (error) {
    console.error('Error fetching data sources:', error);
    throw error;
  }
};

// Future prediction API functions
export const getFuturePrediction = async (
  location: string, 
  predictionDate: string,
  options: {
    travelStage?: string;
    includeEvents?: boolean;
    includeWeather?: boolean;
    includeSeasonality?: boolean;
  } = {}
): Promise<FuturePrediction> => {
  try {
    console.log(`Fetching future prediction for ${location} on ${predictionDate}`);
    
    const requestBody = {
      prediction_date: predictionDate,
      travel_stage: options.travelStage || 'pre_travel',
      include_events: options.includeEvents !== false,
      include_weather: options.includeWeather !== false,
      include_seasonality: options.includeSeasonality !== false,
      include_satellite_cv: true,
    };

    const response = await api.post(`/v1/indicators/predict/${encodeURIComponent(location)}`, requestBody);
    console.log('Future prediction received for', location);
    
    return response.data;
  } catch (error) {
    console.error('Error fetching future prediction:', error);
    throw error;
  }
};

export const getIndicatorWithPrediction = async (
  location: string,
  predictionDate?: string,
  travelStage: string = 'pre_travel'
): Promise<OvercrowdingIndicator> => {
  try {
    console.log(`Fetching indicator for ${location}${predictionDate ? ` on ${predictionDate}` : ' (current)'}`);
    
    const params = new URLSearchParams({
      travel_stage: travelStage
    });
    
    if (predictionDate) {
      params.append('prediction_date', predictionDate);
    }

    const response = await api.get(`/v1/indicators/${encodeURIComponent(location)}/with-prediction?${params}`);
    console.log('Unified API Response:', response.data);
    
    // Transform the response to match our frontend interface
    const data = response.data;
    
    const indicator: OvercrowdingIndicator = {
      location_id: data.location_id || location.toLowerCase(),
      location_name: data.location_name || location,
      latitude: data.latitude || 48.8566,
      longitude: data.longitude || 2.3522,
      crowd_level: data.crowd_level || 'medium',
      last_updated: data.last_updated || new Date().toISOString(),
      confidence: data.confidence || 0.7,
      data_sources: data.data_sources || ['prediction_model'],
      details: {
        population_density: 'Medium',
        tourist_activity: 'Medium',
        weather_conditions: 'Clear',
        events_count: 0,
        transit_status: 'Normal',
        ...data.details
      },
      recommendations: data.recommendations || [],
      alternative_dates: data.alternative_dates || [],
      metadata: data.metadata || {},
      factors: data.details?.satellite_cv_analysis ? {
        cv_factor: data.details.cv_factor || 1.0,
        satellite_cv_analysis: data.details.satellite_cv_analysis
      } : undefined,
      prediction_date: data.prediction_date,
      is_prediction: data.is_prediction || false
    };
    
    return indicator;
  } catch (error) {
    console.error('Error fetching indicator with prediction:', error);
    throw error;
  }
};

// Mobile Congestion API Functions
export const getMobileCongestionData = async (
  location: string,
  radiusKm: number = 2.0,
  includeHistorical: boolean = false
): Promise<MobileCongestionData> => {
  try {
    console.log(`Fetching mobile congestion data for ${location}`);
    
    const params = new URLSearchParams({
      radius_km: radiusKm.toString(),
      include_historical: includeHistorical.toString()
    });

    const response = await api.get(`/v1/api/mobile-congestion/${encodeURIComponent(location)}?${params}`);
    console.log('Mobile congestion data received for', location);
    
    return response.data;
  } catch (error) {
    console.error('Error fetching mobile congestion data:', error);
    throw error;
  }
};

export const getCrowdEstimateFromMobile = async (
  location: string,
  radiusKm: number = 2.0
) => {
  try {
    console.log(`Fetching crowd estimate from mobile data for ${location}`);
    
    const params = new URLSearchParams({
      radius_km: radiusKm.toString()
    });

    const response = await api.get(`/v1/api/mobile-congestion/${encodeURIComponent(location)}/crowd-estimate?${params}`);
    console.log('Mobile crowd estimate received for', location);
    
    return response.data;
  } catch (error) {
    console.error('Error fetching mobile crowd estimate:', error);
    throw error;
  }
};

// Travel Booking API Functions
export const getTravelBookingData = async (
  locationId: string, 
  checkDate?: string, 
  bookingTypes?: string[]
): Promise<TravelBookingData> => {
  console.log(`[API] Fetching travel booking data for location: ${locationId}, date: ${checkDate || 'current'}`);
  
  const params = new URLSearchParams();
  if (checkDate) {
    params.append('check_date', checkDate);
  }
  if (bookingTypes && bookingTypes.length > 0) {
    bookingTypes.forEach(type => params.append('booking_types', type));
  }
  
  const queryString = params.toString();
  const url = `${API_BASE_URL}/api/v1/travel-booking/${locationId}${queryString ? `?${queryString}` : ''}`;
  
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }
  return response.json();
};

export const getTravelBookingSummary = async (locationId: string): Promise<{
  location_id: string;
  overall_pressure: number;
  crowd_level: string;
  top_insights: string[];
}> => {
  console.log(`[API] Fetching travel booking summary for location: ${locationId}`);
  
  const response = await fetch(`${API_BASE_URL}/api/v1/travel-booking/${locationId}/summary`);
  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }
  return response.json();
};
