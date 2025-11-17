import React, { useState } from 'react';
import {
  Box,
  Typography,
  TextField,
  Button,
  Grid,
  Card,
  CardContent,
  CardActions,
  CircularProgress,
  Alert,
  Paper,
  InputAdornment,
  IconButton,
} from '@mui/material';
import { Search as SearchIcon, LocationOn as LocationIcon } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { useSearchDestinations } from '../hooks/useDestinations';
import { Destination, DestinationType } from '../types/api';

const HomePage: React.FC = () => {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedDestination, setSelectedDestination] = useState<Destination | null>(null);
  const navigate = useNavigate();
  
  const {
    mutate: searchDestinations,
    data: searchResults = [],
    isLoading: isSearching,
    error: searchError,
    reset: resetSearch,
  } = useSearchDestinations();

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      searchDestinations({
        query: searchQuery,
        limit: 5,
        types: [DestinationType.CITY, DestinationType.AIRPORT],
      });
    }
  };

  const handleDestinationSelect = (destination: Destination) => {
    setSelectedDestination(destination);
    navigate(`/destination/${destination.id}`);
  };

  return (
    <Box>
      <Paper elevation={2} sx={{ p: 4, mb: 4, borderRadius: 2 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Check Overcrowding Levels
        </Typography>
        <Typography variant="body1" color="text.secondary" paragraph>
          Search for a destination to see current and predicted overcrowding levels.
          Get recommendations for the best times to visit popular locations.
        </Typography>
        
        <Box component="form" onSubmit={handleSearch} sx={{ mt: 4, mb: 2 }}>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={8}>
              <TextField
                fullWidth
                variant="outlined"
                placeholder="Search for a city, airport, or landmark..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                InputProps={{
                  startAdornment: (
                    <InputAdornment position="start">
                      <LocationIcon color="action" />
                    </InputAdornment>
                  ),
                  endAdornment: (
                    <InputAdornment position="end">
                      <IconButton
                        type="submit"
                        color="primary"
                        disabled={!searchQuery.trim() || isSearching}
                      >
                        <SearchIcon />
                      </IconButton>
                    </InputAdornment>
                  ),
                }}
              />
            </Grid>
            <Grid item xs={12} md={4}>
              <Button
                fullWidth
                variant="contained"
                size="large"
                type="submit"
                disabled={!searchQuery.trim() || isSearching}
              >
                {isSearching ? <CircularProgress size={24} /> : 'Search'}
              </Button>
            </Grid>
          </Grid>
        </Box>
      </Paper>

      {searchError && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {searchError.message || 'Failed to search destinations. Please try again.'}
        </Alert>
      )}

      {isSearching && searchQuery && (
        <Box display="flex" justifyContent="center" my={4}>
          <CircularProgress />
        </Box>
      )}

      {!isSearching && searchResults.length > 0 && (
        <Box mb={4}>
          <Typography variant="h6" gutterBottom>
            Search Results
          </Typography>
          <Grid container spacing={2}>
            {searchResults.map((result) => (
              <Grid item xs={12} sm={6} md={4} key={result.id}>
                <Card 
                  variant="outlined" 
                  sx={{ 
                    cursor: 'pointer',
                    '&:hover': {
                      boxShadow: 2,
                      borderColor: 'primary.main',
                    },
                    transition: 'all 0.2s',
                  }}
                  onClick={() => handleDestinationSelect(result)}
                >
                  <CardContent>
                    <Typography variant="h6" component="div">
                      {result.name}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      {result.country_code}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {result.type.charAt(0).toUpperCase() + result.type.slice(1)}
                    </Typography>
                  </CardContent>
                </Card>
              </Grid>
            ))}
          </Grid>
        </Box>
      )}

      {!isSearching && searchQuery && searchResults.length === 0 && (
        <Alert severity="info">
          No destinations found matching "{searchQuery}". Try a different search term.
        </Alert>
      )}

      {/* Featured Destinations */}
      <Box mt={6}>
        <Typography variant="h5" gutterBottom>
          Popular Destinations
        </Typography>
        <Typography variant="body1" color="text.secondary" paragraph>
          Check overcrowding levels for popular travel destinations
        </Typography>
        
        <Grid container spacing={3} mt={2}>
          {[
            { id: 'NYC', name: 'New York City', country: 'US' },
            { id: 'LON', name: 'London', country: 'GB' },
            { id: 'PAR', name: 'Paris', country: 'FR' },
          ].map((city) => (
            <Grid item xs={12} sm={6} md={4} key={city.id}>
              <Card 
                variant="outlined"
                sx={{
                  cursor: 'pointer',
                  '&:hover': {
                    boxShadow: 2,
                    borderColor: 'primary.main',
                  },
                  height: '100%',
                  display: 'flex',
                  flexDirection: 'column',
                  transition: 'all 0.2s',
                }}
                onClick={() => navigate(`/destination/${city.id}`)}
              >
                <Box
                  sx={{
                    height: 140,
                    backgroundColor: 'grey.200',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}
                >
                  <LocationIcon sx={{ fontSize: 60, color: 'grey.500' }} />
                </Box>
                <CardContent sx={{ flexGrow: 1 }}>
                  <Typography variant="h6" component="div">
                    {city.name}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {city.country}
                  </Typography>
                </CardContent>
                <CardActions>
                  <Button size="small" color="primary">
                    View Details
                  </Button>
                </CardActions>
              </Card>
            </Grid>
          ))}
        </Grid>
      </Box>
    </Box>
  );
};

export default HomePage;
