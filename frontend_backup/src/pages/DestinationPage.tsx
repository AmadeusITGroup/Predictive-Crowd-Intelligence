import React, { useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Paper,
  Grid,
  Card,
  CardContent,
  CircularProgress,
  Alert,
  Button,
  Tabs,
  Tab,
  Divider,
  Chip,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
} from '@mui/material';
import {
  LocationOn as LocationIcon,
  Info as InfoIcon,
  Warning as WarningIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  ArrowBack as ArrowBackIcon,
  People as PeopleIcon,
  Flight as FlightIcon,
  Hotel as HotelIcon,
  AccessTime as TimeIcon,
} from '@mui/icons-material';
import { useGetDestination } from '../hooks/useDestinations';
import { useGetOvercrowdingIndicator } from '../hooks/useIndicators';
import { TravelStage, OvercrowdingLevel } from '../types/api';

// Helper component for the overcrowding level indicator
const OvercrowdingLevelIndicator: React.FC<{ level: OvercrowdingLevel }> = ({ level }) => {
  const getLevelInfo = () => {
    switch (level) {
      case 'low':
        return {
          label: 'Low',
          color: 'success.main',
          icon: <CheckCircleIcon />,
        };
      case 'moderate':
        return {
          label: 'Moderate',
          color: 'info.main',
          icon: <InfoIcon />,
        };
      case 'high':
        return {
          label: 'High',
          color: 'warning.main',
          icon: <WarningIcon />,
        };
      case 'extreme':
        return {
          label: 'Extreme',
          color: 'error.main',
          icon: <ErrorIcon />,
        };
      default:
        return { label: 'Unknown', color: 'grey.500', icon: <InfoIcon /> };
    }
  };

  const { label, color, icon } = getLevelInfo();

  return (
    <Box display="flex" alignItems="center" gap={1}>
      <Box sx={{ color }}>{icon}</Box>
      <Typography variant="body1" fontWeight="medium" color={color}>
        {label} Crowding
      </Typography>
    </Box>
  );
};

const DestinationPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [travelStage, setTravelStage] = React.useState<TravelStage>('pre_travel');

  const {
    data: destination,
    isLoading: isLoadingDestination,
    error: destinationError,
  } = useGetDestination(id || '', !!id);

  const {
    data: indicator,
    isLoading: isLoadingIndicator,
    error: indicatorError,
    refetch: refetchIndicator,
  } = useGetOvercrowdingIndicator(id || '', travelStage, undefined, !!id);

  // Refetch indicator when travel stage changes
  useEffect(() => {
    if (id) {
      refetchIndicator();
    }
  }, [travelStage, id, refetchIndicator]);

  const handleBack = () => {
    navigate('/');
  };

  const handleTabChange = (event: React.SyntheticEvent, newValue: TravelStage) => {
    setTravelStage(newValue);
  };

  if (isLoadingDestination) {
    return (
      <Box display="flex" justifyContent="center" my={8}>
        <CircularProgress />
      </Box>
    );
  }

  if (destinationError || !destination) {
    return (
      <Alert severity="error" sx={{ my: 2 }}>
        {destinationError?.message || 'Failed to load destination information.'}
      </Alert>
    );
  }

  return (
    <Box>
      <Button
        startIcon={<ArrowBackIcon />}
        onClick={handleBack}
        sx={{ mb: 2 }}
      >
        Back to Search
      </Button>

      <Paper elevation={2} sx={{ p: 3, mb: 4, borderRadius: 2 }}>
        <Grid container spacing={3}>
          <Grid item xs={12} md={8}>
            <Typography variant="h4" component="h1" gutterBottom>
              {destination.name}
            </Typography>
            <Box display="flex" alignItems="center" gap={1} mb={2}>
              <LocationIcon color="action" />
              <Typography variant="body1" color="text.secondary">
                {destination.country_code}
              </Typography>
              <Chip
                label={destination.type.charAt(0).toUpperCase() + destination.type.slice(1)}
                size="small"
                variant="outlined"
              />
            </Box>
            
            {destination.population && (
              <Box mb={2}>
                <Typography variant="body2" color="text.secondary">
                  Population: {destination.population.toLocaleString()}
                </Typography>
                {destination.tourist_capacity && (
                  <Typography variant="body2" color="text.secondary">
                    Tourist Capacity: {destination.tourist_capacity.toLocaleString()}
                  </Typography>
                )}
              </Box>
            )}
          </Grid>
          
          <Grid item xs={12} md={4}>
            {isLoadingIndicator ? (
              <Box display="flex" justifyContent="center">
                <CircularProgress />
              </Box>
            ) : indicatorError ? (
              <Alert severity="error">
                {indicatorError.message || 'Failed to load overcrowding data.'}
              </Alert>
            ) : indicator ? (
              <Box>
                <Typography variant="h6" gutterBottom>
                  Current Status
                </Typography>
                <Box mb={2}>
                  <OvercrowdingLevelIndicator level={indicator.overcrowding_level} />
                  <Typography variant="body2" color="text.secondary">
                    Last updated: {new Date(indicator.last_updated).toLocaleString()}
                  </Typography>
                </Box>
                
                <Box mb={2}>
                  <Typography variant="subtitle2" gutterBottom>
                    Confidence: {Math.round(indicator.confidence_score * 100)}%
                  </Typography>
                  <Box 
                    sx={{
                      height: 8,
                      backgroundColor: 'grey.200',
                      borderRadius: 4,
                      overflow: 'hidden',
                      mb: 1,
                    }}
                  >
                    <Box
                      sx={{
                        width: `${indicator.confidence_score * 100}%`,
                        height: '100%',
                        backgroundColor: 'primary.main',
                      }}
                    />
                  </Box>
                </Box>
                
                <Box>
                  <Typography variant="subtitle2" gutterBottom>
                    Data Sources:
                  </Typography>
                  <Box display="flex" gap={1} flexWrap="wrap">
                    {indicator.data_sources.map((source) => (
                      <Chip
                        key={source}
                        label={source.replace(/_/g, ' ')}
                        size="small"
                        variant="outlined"
                      />
                    ))}
                  </Box>
                </Box>
              </Box>
            ) : null}
          </Grid>
        </Grid>
      </Paper>

      <Box mb={4}>
        <Tabs
          value={travelStage}
          onChange={handleTabChange}
          variant="fullWidth"
          textColor="primary"
          indicatorColor="primary"
          sx={{ mb: 3 }}
        >
          <Tab 
            label="Pre-Travel" 
            value="pre_travel" 
            icon={<FlightIcon />} 
            iconPosition="start"
          />
          <Tab 
            label="In-Travel" 
            value="in_travel" 
            icon={<PeopleIcon />} 
            iconPosition="start"
          />
          <Tab 
            label="Post-Travel" 
            value="post_travel" 
            icon={<HotelIcon />} 
            iconPosition="start"
          />
        </Tabs>

        <Grid container spacing={3}>
          <Grid item xs={12} md={8}>
            <Paper elevation={2} sx={{ p: 3, mb: 3, borderRadius: 2 }}>
              <Typography variant="h6" gutterBottom>
                Crowding Analysis
              </Typography>
              
              {isLoadingIndicator ? (
                <Box display="flex" justifyContent="center" my={4}>
                  <CircularProgress />
                </Box>
              ) : indicatorError ? (
                <Alert severity="error">
                  {indicatorError.message || 'Failed to load crowding analysis.'}
                </Alert>
              ) : indicator ? (
                <Box>
                  <Box mb={3}>
                    <Typography variant="subtitle1" gutterBottom>
                      Current Crowd Level
                    </Typography>
                    <Box display="flex" alignItems="center" gap={2} mb={2}>
                      <Box
                        sx={{
                          width: '100%',
                          height: 40,
                          backgroundColor: 'grey.200',
                          borderRadius: 2,
                          overflow: 'hidden',
                          position: 'relative',
                        }}
                      >
                        <Box
                          sx={{
                            position: 'absolute',
                            top: 0,
                            left: 0,
                            height: '100%',
                            width: `${indicator.current_crowd_level * 100}%`,
                            backgroundColor: (theme) => {
                              if (indicator.overcrowding_level === 'low') return theme.palette.success.main;
                              if (indicator.overcrowding_level === 'moderate') return theme.palette.info.main;
                              if (indicator.overcrowding_level === 'high') return theme.palette.warning.main;
                              return theme.palette.error.main;
                            },
                            opacity: 0.8,
                          }}
                        />
                        <Box
                          sx={{
                            position: 'absolute',
                            top: '50%',
                            left: '50%',
                            transform: 'translate(-50%, -50%)',
                            fontWeight: 'bold',
                            color: 'grey.800',
                          }}
                        >
                          {Math.round(indicator.current_crowd_level * 100)}% of capacity
                        </Box>
                      </Box>
                    </Box>
                  </Box>

                  <Divider sx={{ my: 3 }} />

                  <Box>
                    <Typography variant="subtitle1" gutterBottom>
                      Travel Stage: {travelStage.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join('-')}
                    </Typography>
                    <Typography variant="body2" paragraph>
                      {travelStage === 'pre_travel' && (
                        'Plan your trip with insights into expected crowd levels during your travel dates.'
                      )}
                      {travelStage === 'in_travel' && (
                        'Get real-time updates on current crowd levels and adjust your plans accordingly.'
                      )}
                      {travelStage === 'post_travel' && (
                        'Share your experience and help improve our predictions for future travelers.'
                      )}
                    </Typography>
                  </Box>
                </Box>
              ) : null}
            </Paper>
          </Grid>

          <Grid item xs={12} md={4}>
            <Paper elevation={2} sx={{ p: 3, borderRadius: 2, mb: 3 }}>
              <Typography variant="h6" gutterBottom>
                Recommendations
              </Typography>
              
              {isLoadingIndicator ? (
                <Box display="flex" justifyContent="center">
                  <CircularProgress size={24} />
                </Box>
              ) : indicatorError ? (
                <Alert severity="error">
                  Failed to load recommendations.
                </Alert>
              ) : indicator && indicator.recommendations.length > 0 ? (
                <List dense>
                  {indicator.recommendations.map((rec, index) => (
                    <ListItem key={index} disableGutters>
                      <ListItemIcon sx={{ minWidth: 32 }}>
                        <InfoIcon color="primary" fontSize="small" />
                      </ListItemIcon>
                      <ListItemText primary={rec} />
                    </ListItem>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" color="text.secondary">
                  No specific recommendations available at this time.
                </Typography>
              )}
            </Paper>

            <Paper elevation={2} sx={{ p: 3, borderRadius: 2 }}>
              <Typography variant="h6" gutterBottom>
                Quick Tips
              </Typography>
              <List dense>
                <ListItem disableGutters>
                  <ListItemIcon sx={{ minWidth: 32 }}>
                    <TimeIcon color="primary" fontSize="small" />
                  </ListItemIcon>
                  <ListItemText primary="Visit popular attractions early in the morning or late in the afternoon to avoid crowds." />
                </ListItem>
                <ListItem disableGutters>
                  <ListItemIcon sx={{ minWidth: 32 }}>
                    <InfoIcon color="primary" fontSize="small" />
                  </ListItemIcon>
                  <ListItemText primary="Check for local events that might affect crowd levels." />
                </ListItem>
                <ListItem disableGutters>
                  <ListItemIcon sx={{ minWidth: 32 }}>
                    <PeopleIcon color="primary" fontSize="small" />
                  </ListItemIcon>
                  <ListItemText primary="Consider alternative, less crowded destinations nearby." />
                </ListItem>
              </List>
            </Paper>
          </Grid>
        </Grid>
      </Box>
    </Box>
  );
};

export default DestinationPage;
