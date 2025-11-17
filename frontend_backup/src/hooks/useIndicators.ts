import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { OvercrowdingIndicator, IndicatorRequest, TravelStage } from '../types/api';

export const useGetOvercrowdingIndicator = (
  locationId: string,
  travelStage: TravelStage = 'pre_travel',
  dateRange?: [string, string],
  enabled: boolean = true
) => {
  return useQuery<OvercrowdingIndicator, Error>(
    ['indicator', locationId, travelStage, dateRange],
    () => apiService.getOvercrowdingIndicator(locationId, travelStage, dateRange),
    {
      enabled: !!locationId && enabled,
      staleTime: 5 * 60 * 1000, // 5 minutes
      refetchOnWindowFocus: false,
    }
  );
};

export const useGetBatchIndicators = () => {
  return useMutation(
    (requests: IndicatorRequest[]) => apiService.getBatchIndicators(requests)
  );
};

export const useRefreshIndicators = () => {
  const queryClient = useQueryClient();
  
  return (locationId?: string) => {
    if (locationId) {
      // Invalidate specific indicator
      queryClient.invalidateQueries(['indicator', locationId]);
    } else {
      // Invalidate all indicators
      queryClient.invalidateQueries(['indicator']);
    }
  };
};
