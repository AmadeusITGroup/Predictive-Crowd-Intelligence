import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { Destination, DestinationSearch, DestinationType } from '../types/api';

export const useGetDestination = (destinationId: string, enabled: boolean = true) => {
  return useQuery<Destination, Error>(
    ['destination', destinationId],
    () => apiService.getDestination(destinationId),
    {
      enabled: !!destinationId && enabled,
      staleTime: 30 * 60 * 1000, // 30 minutes
      refetchOnWindowFocus: false,
    }
  );
};

export const useSearchDestinations = () => {
  return useMutation(
    ({ query, limit, types }: { query: string; limit?: number; types?: DestinationType[] }) =>
      apiService.searchDestinations(query, limit, types)
  );
};

export const usePrefetchDestination = () => {
  const queryClient = useQueryClient();
  
  return (destinationId: string) => {
    return queryClient.prefetchQuery(
      ['destination', destinationId],
      () => apiService.getDestination(destinationId),
      { staleTime: 30 * 60 * 1000 } // 30 minutes
    );
  };
};
