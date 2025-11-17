import axios, { AxiosError, AxiosInstance } from 'axios';
import {
  OvercrowdingIndicator,
  BatchIndicatorRequest,
  BatchIndicatorResponse,
  Destination,
  DestinationSearch,
  ApiError,
  TravelStage,
  DataSource,
} from '../types/api';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
const API_VERSION = 'v2'; // Using v2 API by default

class ApiService {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: `${API_BASE_URL}/api/${API_VERSION}`,
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
      timeout: 10000, // 10 seconds
    });

    // Add request interceptor for authentication if needed
    this.client.interceptors.request.use(
      (config) => {
        // Add auth token if available
        const token = localStorage.getItem('auth_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Add response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response?.status === 401) {
          // Handle unauthorized
          console.error('Unauthorized access - please login again');
        } else if (error.response?.status === 429) {
          // Handle rate limiting
          console.error('Rate limit exceeded - please try again later');
        }
        return Promise.reject(this.handleError(error));
      }
    );
  }

  private handleError(error: unknown): ApiError {
    if (axios.isAxiosError(error)) {
      const axiosError = error as AxiosError<{ detail: string | object }>;
      let message = 'An unknown error occurred';
      
      if (axiosError.response) {
        const responseData = axiosError.response.data;
        if (typeof responseData === 'object' && responseData !== null) {
          if ('detail' in responseData) {
            message = typeof responseData.detail === 'string' 
              ? responseData.detail 
              : JSON.stringify(responseData.detail);
          } else {
            message = JSON.stringify(responseData);
          }
        } else if (typeof responseData === 'string') {
          message = responseData;
        }
      }
      
      return {
        message,
        status: axiosError.response?.status,
        details: axiosError.response?.data,
        code: axiosError.code,
      };
    }
    
    return { 
      message: error instanceof Error ? error.message : 'An unknown error occurred',
    };
  }

  // --- Overcrowding Indicators (v2) ---
  
  /**
   * Get the overcrowding indicator for a specific location
   */
  async getOvercrowdingIndicator(
    locationId: string,
    travelStage: TravelStage = TravelStage.PRE_TRAVEL,
    dateRange?: [string, string],
    includeSources: boolean = false
  ): Promise<OvercrowdingIndicator> {
    try {
      const params = new URLSearchParams({
        travel_stage: travelStage,
        include_sources: String(includeSources),
      });
      
      if (dateRange) {
        params.append('date_range', dateRange.join(','));
      }
      
      const response = await this.client.get<OvercrowdingIndicator>(
        `/indicators/${locationId}`,
        { params }
      );
      return response.data;
    } catch (error) {
      throw this.handleError(error);
    }
  }

  /**
   * Get overcrowding indicators for multiple locations in a single request
   */
  async getBatchIndicators(
    request: BatchIndicatorRequest
  ): Promise<BatchIndicatorResponse> {
    try {
      const response = await this.client.post<BatchIndicatorResponse>(
        '/indicators/batch',
        request
      );
      return response.data;
    } catch (error) {
      throw this.handleError(error);
    }
  }
  
  /**
   * List all available data sources and their status
   */
  async listDataSources(): Promise<DataSource[]> {
    try {
      const response = await this.client.get<DataSource[]>('/indicators/sources');
      return response.data;
    } catch (error) {
      throw this.handleError(error);
    }
  }

  // Destinations
  async getDestination(destinationId: string): Promise<Destination> {
    try {
      const response = await this.client.get<Destination>(
        `/api/v1/destinations/${destinationId}`
      );
      return response.data;
    } catch (error) {
      return this.handleError(error);
    }
  }

  async searchDestinations(
    query: string,
    limit: number = 10,
    types?: string[]
  ): Promise<Destination[]> {
    try {
      const response = await this.client.post<Destination[]>(
        '/api/v1/destinations/search',
        { query, limit, types }
      );
      return response.data;
    } catch (error) {
      return this.handleError(error);
    }
  }
}

export const apiService = new ApiService();
