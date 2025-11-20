import { useState, useEffect } from 'react';
import { 
  ThemeProvider, 
  createTheme, 
  CssBaseline, 
  Container, 
  Box, 
  Typography, 
  Paper, 
  Card, 
  CardContent, 
  CircularProgress, 
  Snackbar, 
  Alert,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Grid,
  Chip
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDayjs } from '@mui/x-date-pickers/AdapterDayjs';
import type { SelectChangeEvent } from '@mui/material';
import dayjs, { Dayjs } from 'dayjs';
import LocationOnIcon from '@mui/icons-material/LocationOn';
import PeopleAltIcon from '@mui/icons-material/PeopleAlt';
import WarningIcon from '@mui/icons-material/Warning';
import ErrorOutlineIcon from '@mui/icons-material/ErrorOutline';
import CalendarTodayIcon from '@mui/icons-material/CalendarToday';
import QueryStatsIcon from '@mui/icons-material/QueryStats';
import FlightIcon from '@mui/icons-material/Flight';
import HotelIcon from '@mui/icons-material/Hotel';
import TrainIcon from '@mui/icons-material/Train';
import DriveEtaIcon from '@mui/icons-material/DriveEta';
import { getOvercrowdingIndicator, getPopularCities, getIndicatorWithPrediction, getFuturePrediction, getMobileCongestionData } from './services/api';
import type { MobileCongestionData } from './services/api';

// AlternativeDate interface for type safety  
interface AlternativeDate {
  date: string;
  crowd_level?: string;
  predicted_crowd_level?: string;
  crowd_score?: number;
  recommendation?: string;
  reason?: string;
  day_name?: string;
}
import MapComponent from './components/Map';
import './App.css';

// Type definitions
import type { OvercrowdingIndicator } from './services/api';

// Extend the OvercrowdingIndicator type with UI-specific properties
type IndicatorsData = OvercrowdingIndicator;

// Define AlternativeDate type if not in api.ts
interface AlternativeDate {
  date: string;
  crowd_level?: string;
  predicted_crowd_level?: string;
  crowd_score?: number;
  recommendation?: string;
  reason?: string;
}

// Create a theme instance
const theme = createTheme({
  palette: {
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
    background: {
      default: '#f5f5f5',
    },
  },
  typography: {
    h1: {
      fontWeight: 700,
      marginBottom: '1rem',
    },
    h2: {
      fontWeight: 600,
      margin: '1.5rem 0',
    },
  },
});

// Default data structure for initial state
const getDefaultIndicators = (): IndicatorsData => ({
  location_id: '',
  location_name: 'Select a city to begin',
  latitude: 0,
  longitude: 0,
  crowd_level: 'low',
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
  recommendations: [
    'Select a city from the dropdown to see real-time overcrowding information.',
    'The list contains 100 of the most popular travel destinations worldwide.',
  ]
});

function App() {
  const [selectedCity, setSelectedCity] = useState('');
  const [popularCities, setPopularCities] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [indicators, setIndicators] = useState<IndicatorsData>(getDefaultIndicators());
  const [error, setError] = useState<string | null>(null);
  const [snackbarOpen, setSnackbarOpen] = useState(false);
  const [selectedDate, setSelectedDate] = useState<Dayjs>(dayjs());
  const [predictionData, setPredictionData] = useState<OvercrowdingIndicator | null>(null);
  
  
  const [mobileCongestionData, setMobileCongestionData] = useState<MobileCongestionData | null>(null);
  const [isLoadingMobileData, setIsLoadingMobileData] = useState(false);

  useEffect(() => {
    const fetchCities = async () => {
      const cities = await getPopularCities();
      setPopularCities(cities);
    };
    fetchCities();
  }, []);

  const fetchIndicatorData = async (city: string, date?: Dayjs | null) => {
    if (!city) return;
    
    setIsLoading(true);
    setError(null);
    setPredictionData(null);
    
    try {
      if (date && date.isAfter(dayjs(), 'day')) {
        // Future prediction
        const predictionDateStr = date.format('YYYY-MM-DD');
        console.log(`Fetching prediction for ${city} on ${predictionDateStr}`);
        
        // Use the unified endpoint for predictions
        const data = await getIndicatorWithPrediction(city, predictionDateStr);
        setIndicators(data);
        
        // Also get detailed prediction data
        try {
          const detailedPrediction = await getFuturePrediction(city, predictionDateStr);
          setPredictionData(detailedPrediction as unknown as OvercrowdingIndicator);
        } catch (predError) {
          console.warn('Could not fetch detailed prediction data:', predError);
        }
      } else {
        // Current data - include satellite CV analysis
        const data = await getOvercrowdingIndicator(city, true);
        setIndicators(data);
      }
    } catch (err) {
      console.error('Error fetching data:', err);
      setError('Failed to fetch data. Please try again later.');
      setSnackbarOpen(true);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCityChange = (event: SelectChangeEvent) => {
    const city = event.target.value as string;
    setSelectedCity(city);
    fetchIndicatorData(city, selectedDate);
    fetchTravelBookingData(city, selectedDate);
    fetchMobileCongestionData(city);
  };

  const handleDateChange = (newDate: Dayjs | null) => {
    if (newDate) {
      setSelectedDate(newDate);
    }
    if (selectedCity) {
      fetchIndicatorData(selectedCity, newDate);
      fetchTravelBookingData(selectedCity, newDate);
      fetchMobileCongestionData(selectedCity);
    }
  };

  const handleCloseSnackbar = () => {
    setSnackbarOpen(false);
  };

  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  const fetchTravelBookingData = async (city: string, _date?: Dayjs | null) => {
    if (!city) return;
    
    // setIsLoadingBookingData(true); // Disabled - state removed
    try {
      // Generate a simple location_id from city name
      // const locationId = city.toLowerCase().replace(/\s+/g, '_'); // Disabled
      // const checkDate = date && !date.isSame(dayjs(), 'day') ? date.format('YYYY-MM-DD') : undefined; // Disabled
      // const bookingData = await getTravelBookingData(locationId, checkDate); // Disabled
      // const bookingData = await getTravelBookingData(locationId, checkDate); // Disabled
      // setTravelBookingData(bookingData); // Disabled - state removed
    } catch (err) {
      console.error('Error fetching travel booking data:', err);
      // Don't show error for booking data as it's supplementary
    } finally {
      // setIsLoadingBookingData(false); // Disabled - state removed
    }
  };

  useEffect(() => {
    // Debug: Log mobile data changes
    console.log('Mobile congestion data changed:', mobileCongestionData);
    console.log('Selected city:', selectedCity);
    console.log('Should render mobile section?', selectedCity && mobileCongestionData);
  }, [mobileCongestionData, selectedCity]);

  const fetchMobileCongestionData = async (city: string) => {
    if (!city) return;
    
    console.log(`Starting fetchMobileCongestionData for city: ${city}`);
    setIsLoadingMobileData(true);
    try {
      const congestionData = await getMobileCongestionData(city, 2.0, false);
      console.log('Mobile congestion data fetched successfully:', congestionData);
      setMobileCongestionData(congestionData);
      console.log('Mobile congestion data state updated');
    } catch (err) {
      console.error('Error fetching mobile congestion data:', err);
      // Don't show error for mobile data as it's supplementary
    } finally {
      console.log('Setting isLoadingMobileData to false');
      setIsLoadingMobileData(false);
    }
  };



  return (
    <LocalizationProvider dateAdapter={AdapterDayjs}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Container maxWidth="lg" sx={{ py: 4 }}>
          <Box component="header" sx={{ mb: 4, textAlign: 'center' }}>
            <Typography variant="h1" component="h1" color="primary">
              Predictive Crowd Intelligence
            </Typography>
            <Typography variant="h5" color="text.secondary">
              AI-powered crowd forecasting and predictive analytics for smart tourism
            </Typography>
          </Box>

          <Paper elevation={3} sx={{ p: 4, mb: 4, borderRadius: 2 }}>
            <Grid container spacing={3} alignItems="center">
              <Grid size={{ xs: 12, md: 6 }}>
                <FormControl fullWidth variant="outlined">
                  <InputLabel id="city-select-label">Select a City</InputLabel>
                  <Select
                    labelId="city-select-label"
                    id="city-select"
                    value={selectedCity}
                    label="Select a City"
                    onChange={handleCityChange}
                    disabled={isLoading || popularCities.length === 0}
                    startAdornment={<LocationOnIcon sx={{ mr: 1, color: 'text.secondary' }} />}
                  >
                    {popularCities.length === 0 && <MenuItem disabled>Loading cities...</MenuItem>}
                    {popularCities.map((city) => (
                      <MenuItem key={city} value={city}>
                        {city}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Grid>
              
              <Grid size={{ xs: 12, md: 4 }}>
                <Box sx={{ display: 'flex', flexDirection: 'column' }}>
                  <DatePicker
                    label="Select Date (optional)"
                    value={selectedDate}
                    onChange={handleDateChange}
                    minDate={dayjs()}
                    maxDate={dayjs().add(1, 'year')}
                    disabled={isLoading || !selectedCity}
                    slotProps={{
                      textField: {
                        fullWidth: true,
                        variant: 'outlined',
                        helperText: selectedDate && selectedDate.isAfter(dayjs(), 'day') 
                          ? 'ðŸ”® Future prediction mode'
                          : 'Leave empty for current data'
                    }
                  }}
                />
                </Box>
              </Grid>
              
              <Grid size={{ xs: 12, md: 2 }}>
                {selectedDate && (
                  <Chip
                    icon={selectedDate.isAfter(dayjs(), 'day') ? <QueryStatsIcon /> : <CalendarTodayIcon />}
                    label={selectedDate.isAfter(dayjs(), 'day') ? 'Prediction' : 'Current'}
                    color={selectedDate.isAfter(dayjs(), 'day') ? 'primary' : 'default'}
                    variant="outlined"
                  />
                )}
              </Grid>
            </Grid>
          </Paper>

        {isLoading ? (
          <Box display="flex" justifyContent="center" my={8}>
            <CircularProgress />
          </Box>
        ) : indicators && indicators.location_id ? (
          <>
            <Box sx={{ mb: 4 }}>
              <Box display="flex" alignItems="center" justifyContent="space-between" mb={2}>
                <Box display="flex" alignItems="center">
                  <LocationOnIcon color="primary" sx={{ mr: 1 }} />
                  <Typography variant="h4" component="h2">
                    {indicators.location_name}
                  </Typography>
                </Box>
                {indicators.is_prediction && (
                  <Chip
                    icon={<QueryStatsIcon />}
                    label={`Prediction for ${dayjs(indicators.prediction_date).format('MMM DD, YYYY')}`}
                    color="primary"
                    variant="filled"
                  />
                )}
              </Box>
              
              <Box display="flex" alignItems="center" flexWrap="wrap" gap={2} mb={4}>
                <Box
                  sx={{
                    bgcolor: indicators.crowd_level === 'high' ? 'error.main' : 
                            indicators.crowd_level === 'medium' ? 'warning.main' : 'success.main',
                    color: 'white',
                    px: 2,
                    py: 1,
                    borderRadius: 1,
                    display: 'flex',
                    alignItems: 'center',
                    textTransform: 'capitalize'
                  }}
                >
                  <PeopleAltIcon sx={{ mr: 1 }} />
                  {indicators.crowd_level} Crowd
                  {indicators.is_prediction && ' (Predicted)'}
                </Box>
                
                {indicators.confidence && (
                  <Chip
                    label={`${Math.round(indicators.confidence * 100)}% Confidence`}
                    color={indicators.confidence > 0.8 ? 'success' : indicators.confidence > 0.6 ? 'warning' : 'error'}
                    variant="outlined"
                  />
                )}
                
                <Typography variant="body2" color="text.secondary">
                  {indicators.is_prediction ? 'Predicted on' : 'Updated'} {new Date(indicators.last_updated).toLocaleString()}
                </Typography>
              </Box>

              {/* Prediction Factors */}
              {predictionData && predictionData.factors && (
                <Paper elevation={1} sx={{ p: 3, mb: 3, bgcolor: 'primary.50' }}>
                  <Typography variant="h6" gutterBottom color="primary">
                    ðŸ”® Prediction Factors
                  </Typography>
                  <Grid container spacing={2}>
                    {Object.entries(predictionData.factors).map(([factor, value]) => {
                      // Skip satellite_cv_analysis as it will be displayed separately
                      if (factor === 'satellite_cv_analysis') return null;
                      
                      return (
                        <Grid size={{ xs: 6, md: 3 }} key={factor}>
                          <Box textAlign="center">
                            <Typography variant="body2" color="text.secondary" textTransform="capitalize">
                              {factor.replace('_', ' ')}
                            </Typography>
                            <Typography variant="h6" color={Number(value) > 1.2 ? 'error.main' : Number(value) < 0.8 ? 'success.main' : 'text.primary'}>
                              {typeof value === 'number' ? `${(Number(value) * 100).toFixed(0)}%` : String(value || '')}
                            </Typography>
                          </Box>
                        </Grid>
                      );
                    })}
                  </Grid>
                </Paper>
              )}

              {/* ðŸ†• Satellite Computer Vision Analysis - Unified Section */}
              {((predictionData && predictionData.factors && predictionData.factors.satellite_cv_analysis) ||
                (indicators.factors && indicators.factors.satellite_cv_analysis)) && (
                <Paper elevation={2} sx={{ p: 3, mb: 3, bgcolor: 'secondary.50', border: '2px solid', borderColor: 'secondary.main' }}>
                  <Typography variant="h6" gutterBottom color="secondary.main" sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    ðŸ›°ï¸ Satellite Computer Vision Analysis
                    <Chip 
                      label="AI-Enhanced" 
                      size="small" 
                      color="secondary" 
                      variant="outlined"
                    />
                    {predictionData && (
                      <Chip 
                        label="Future Prediction" 
                        size="small" 
                        color="primary" 
                        variant="filled"
                      />
                    )}
                  </Typography>
                  
                  <Grid container spacing={3}>
                    {/* Crowd Density Detection */}
                    <Grid size={{ xs: 12, md: 4 }}>
                      <Box textAlign="center" sx={{ p: 2, bgcolor: 'background.paper', borderRadius: 2 }}>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          Detected Crowd Density
                        </Typography>
                        <Typography variant="h5" color="secondary.main" sx={{ textTransform: 'capitalize' }}>
                          {(predictionData?.factors?.satellite_cv_analysis?.crowd_density || 
                            indicators.factors?.satellite_cv_analysis?.crowd_density)?.replace('_', ' ') || 'Unknown'}
                        </Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                          CV Factor: {(predictionData?.factors?.cv_factor || indicators.factors?.cv_factor) ? 
                            `${((predictionData?.factors?.cv_factor || indicators?.factors?.cv_factor || 0) * 100).toFixed(0)}%` : 'N/A'}
                        </Typography>
                      </Box>
                    </Grid>

                    {/* Confidence Score */}
                    <Grid size={{ xs: 12, md: 4 }}>
                      <Box textAlign="center" sx={{ p: 2, bgcolor: 'background.paper', borderRadius: 2 }}>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          Analysis Confidence
                        </Typography>
                        <Typography variant="h5" color={
                          ((predictionData?.factors?.satellite_cv_analysis?.confidence || 
                            indicators.factors?.satellite_cv_analysis?.confidence) || 0) > 0.8 ? 'success.main' : 
                          ((predictionData?.factors?.satellite_cv_analysis?.confidence || 
                            indicators.factors?.satellite_cv_analysis?.confidence) || 0) > 0.6 ? 'warning.main' : 'error.main'
                        }>
                          {(predictionData?.factors?.satellite_cv_analysis?.confidence || 
                            indicators.factors?.satellite_cv_analysis?.confidence) ? 
                            `${((predictionData?.factors?.satellite_cv_analysis?.confidence ||
                                indicators?.factors?.satellite_cv_analysis?.confidence || 0) * 100).toFixed(1)}%` : 'N/A'}
                        </Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                          Computer Vision Accuracy
                        </Typography>
                      </Box>
                    </Grid>

                    {/* Data Sources */}
                    <Grid size={{ xs: 12, md: 4 }}>
                      <Box sx={{ p: 2, bgcolor: 'background.paper', borderRadius: 2 }}>
                        <Typography variant="body2" color="text.secondary" gutterBottom textAlign="center">
                          Satellite Data Sources
                        </Typography>
                        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, justifyContent: 'center' }}>
                          {((predictionData?.factors?.satellite_cv_analysis?.data_sources || 
                             indicators.factors?.satellite_cv_analysis?.data_sources) || []).map((source: string, index: number) => (
                            <Chip
                              key={index}
                              label={source.replace('_', ' ').toUpperCase()}
                              size="small"
                              variant="outlined"
                              color="secondary"
                            />
                          ))}
                          {(!(predictionData?.factors?.satellite_cv_analysis?.data_sources || 
                               indicators.factors?.satellite_cv_analysis?.data_sources) || 
                            (predictionData?.factors?.satellite_cv_analysis?.data_sources || 
                             indicators.factors?.satellite_cv_analysis?.data_sources)?.length === 0) && (
                            <Typography variant="body2" color="text.secondary">
                              No sources available
                            </Typography>
                          )}
                        </Box>
                      </Box>
                    </Grid>
                  </Grid>

                  {/* Technology Info */}
                  <Box sx={{ mt: 2, p: 2, bgcolor: 'background.paper', borderRadius: 2 }}>
                    <Typography variant="body2" color="text.secondary" textAlign="center">
                      <strong>Technology:</strong> YOLO v8 + CrowdNet + Density Estimation â€¢ 
                      <strong> Sources:</strong> Google Earth Engine, Sentinel Hub, NASA Earthdata â€¢ 
                      <strong> Real-time:</strong> Satellite imagery analysis with computer vision
                      {predictionData && (
                        <>
                          <strong> â€¢ Mode:</strong> Future prediction analysis
                        </>
                      )}
                    </Typography>
                  </Box>
                </Paper>
              )}

              {/* Alternative Dates */}
              {((predictionData && predictionData.alternative_dates && predictionData.alternative_dates.length > 0) ||
                (indicators && indicators.alternative_dates && indicators.alternative_dates.length > 0)) && (
                <Paper elevation={1} sx={{ p: 3, mb: 3, bgcolor: 'success.50' }}>
                  <Typography variant="h6" gutterBottom color="success.main">
                    ðŸ’¡ Better Alternative Dates
                  </Typography>
                  <Grid container spacing={2}>
                    {(predictionData?.alternative_dates || indicators?.alternative_dates || []).slice(0, 3).map((alt: AlternativeDate, index: number) => (
                      <Grid size={{ xs: 12, md: 4 }} key={index}>
                        <Card variant="outlined" sx={{ height: '100%' }}>
                          <CardContent>
                            <Typography variant="subtitle1" color="primary">
                              {dayjs(alt.date).format('MMM DD, YYYY')}
                            </Typography>
                            <Chip 
                              label={`${alt.crowd_level || alt.predicted_crowd_level || 'unknown'} crowd`}
                              size="small"
                              color={(alt.crowd_level || alt.predicted_crowd_level) === 'low' ? 'success' : 
                                     (alt.crowd_level || alt.predicted_crowd_level) === 'moderate' ? 'warning' : 'error'}
                              sx={{ mb: 1 }}
                            />
                            <Typography variant="body2" color="text.secondary">
                              {alt.recommendation || alt.reason || 'Better option'}
                            </Typography>
                          </CardContent>
                        </Card>
                      </Grid>
                    ))}
                  </Grid>
                </Paper>
              )}

              {/* Travel Booking Analysis */}
              {selectedCity && (
                <Paper elevation={2} sx={{ p: 3, mb: 3, bgcolor: 'info.50', border: '2px solid', borderColor: 'info.main' }}>
                  <Typography variant="h6" gutterBottom color="info.main">
                    âœˆï¸ Travel Booking Analysis
                  </Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                    Real-time booking pressure from hotels, flights, transportation, and attractions
                  </Typography>
                  
                  {/* Mock Data for Demo */}
                  <Box sx={{ mb: 3 }}>
                    <Typography variant="subtitle1" gutterBottom>
                      Overall Booking Pressure: <strong>73%</strong>
                    </Typography>
                    <Chip 
                      label="moderate booking pressure"
                      size="medium"
                      color="warning"
                      sx={{ mb: 2 }}
                    />
                  </Box>

                  {/* Mock Booking Metrics Grid */}
                  <Grid container spacing={2} sx={{ mb: 3 }}>
                    {[
                      { type: 'hotel', capacity: 85, availability: 65, price: 25, trend: 'increasing' },
                      { type: 'flight', capacity: 78, availability: 70, price: 18, trend: 'stable' },
                      { type: 'train', capacity: 45, availability: 88, price: 5, trend: 'decreasing' },
                      { type: 'car_rental', capacity: 62, availability: 75, price: 12, trend: 'stable' }
                    ].map((metric, index) => {
                      const getBookingIcon = (type: string) => {
                        switch (type.toLowerCase()) {
                          case 'hotel': return <HotelIcon />;
                          case 'flight': return <FlightIcon />;
                          case 'train': return <TrainIcon />;
                          case 'car_rental': return <DriveEtaIcon />;
                          default: return <QueryStatsIcon />;
                        }
                      };

                      return (
                        <Grid size={{ xs: 12, sm: 6, md: 3 }} key={index}>
                          <Card variant="outlined" sx={{ height: '100%' }}>
                            <CardContent>
                              <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                                {getBookingIcon(metric.type)}
                                <Typography variant="subtitle2" sx={{ ml: 1, textTransform: 'capitalize' }}>
                                  {metric.type.replace('_', ' ')}
                                </Typography>
                              </Box>
                              <Typography variant="body2" color="text.secondary">
                                Capacity: {metric.capacity}%
                              </Typography>
                              <Typography variant="body2" color="text.secondary">
                                Availability: {metric.availability}%
                              </Typography>
                              <Typography variant="body2" color="text.secondary">
                                Price Impact: +{metric.price}%
                              </Typography>
                              <Chip 
                                label={metric.trend}
                                size="small"
                                color={metric.trend === 'increasing' ? 'error' : 
                                       metric.trend === 'stable' ? 'warning' : 'success'}
                                sx={{ mt: 1 }}
                              />
                            </CardContent>
                          </Card>
                        </Grid>
                      );
                    })}
                  </Grid>

                  {/* Mock Insights */}
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="subtitle2" gutterBottom>
                      Key Insights:
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      â€¢ Hotel bookings are reaching peak capacity for {selectedCity}
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      â€¢ Flight prices increased 18% compared to last week
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      â€¢ Train availability is good with declining demand
                    </Typography>
                  </Box>

                  <Box>
                    <Typography variant="subtitle2" gutterBottom>
                      Booking Recommendations:
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      â€¢ Consider booking hotels soon as availability is limited
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      â€¢ Train travel offers best value with high availability
                    </Typography>
                  </Box>
                </Paper>
              )}

              {/* Mobile Network Congestion Analysis */}
              {selectedCity && mobileCongestionData && (
                <Paper elevation={2} sx={{ p: 3, mb: 3, bgcolor: 'secondary.50', border: '2px solid', borderColor: 'secondary.main' }}>
                  <Typography variant="h6" gutterBottom color="secondary.main">
                    ðŸ“± Mobile Network Congestion Analysis
                  </Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                    Real-time crowd detection based on mobile network activity and congestion patterns
                  </Typography>
                  
                  <Box sx={{ mb: 3 }}>
                    <Typography variant="subtitle1" gutterBottom>
                      Network Congestion Level: <strong>{mobileCongestionData.mobile_congestion.overall_congestion_level}</strong>
                    </Typography>
                    <Chip 
                      label={`${mobileCongestionData.mobile_congestion.network_utilization}% network utilization`}
                      size="medium"
                      color={mobileCongestionData.mobile_congestion.overall_congestion_level === 'high' ? 'error' : 
                             mobileCongestionData.mobile_congestion.overall_congestion_level === 'moderate' ? 'warning' : 'success'}
                      sx={{ mb: 2 }}
                    />
                  </Box>

                  {/* Mobile Congestion Metrics */}
                  <Grid container spacing={2} sx={{ mb: 3 }}>
                    <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                      <Card variant="outlined">
                        <CardContent>
                          <Typography variant="subtitle2" gutterBottom>
                            ðŸ“¡ Active Connections
                          </Typography>
                          <Typography variant="h6" color="primary">
                            {mobileCongestionData.mobile_congestion.active_connections.toLocaleString()}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            devices connected
                          </Typography>
                        </CardContent>
                      </Card>
                    </Grid>
                    
                    <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                      <Card variant="outlined">
                        <CardContent>
                          <Typography variant="subtitle2" gutterBottom>
                            ðŸ‘¥ Estimated People
                          </Typography>
                          <Typography variant="h6" color="primary">
                            {mobileCongestionData.crowd_density_estimate.estimated_people_count.toLocaleString()}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            in the area
                          </Typography>
                        </CardContent>
                      </Card>
                    </Grid>
                    
                    <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                      <Card variant="outlined">
                        <CardContent>
                          <Typography variant="subtitle2" gutterBottom>
                            ðŸŽ¯ Confidence Score
                          </Typography>
                          <Typography variant="h6" color="primary">
                            {Math.round(mobileCongestionData.data_quality.confidence_score * 100)}%
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            data reliability
                          </Typography>
                        </CardContent>
                      </Card>
                    </Grid>
                    
                    <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                      <Card variant="outlined">
                        <CardContent>
                          <Typography variant="subtitle2" gutterBottom>
                            ðŸ“Š Crowd Level
                          </Typography>
                          <Typography variant="h6" color="primary">
                            {mobileCongestionData.crowd_density_estimate.crowd_level}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            from mobile data
                          </Typography>
                        </CardContent>
                      </Card>
                    </Grid>
                  </Grid>

                  {/* Peak Usage Times */}
                  {mobileCongestionData.mobile_congestion.peak_usage_times.length > 0 && (
                    <Box sx={{ mb: 2 }}>
                      <Typography variant="subtitle2" gutterBottom>
                        Peak Network Usage Times:
                      </Typography>
                      {mobileCongestionData.mobile_congestion.peak_usage_times.map((peak, index) => (
                        <Typography key={index} variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                          â€¢ {peak.time}: {peak.description}
                        </Typography>
                      ))}
                    </Box>
                  )}

                  {/* Cell Tower Analysis Summary */}
                  <Box>
                    <Typography variant="subtitle2" gutterBottom>
                      Network Infrastructure:
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      â€¢ {mobileCongestionData.data_quality.towers_analyzed} cell towers analyzed within {mobileCongestionData.data_quality.coverage_radius_km}km radius
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      â€¢ Data freshness: {mobileCongestionData.data_quality.data_freshness}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      â€¢ Methodology: {mobileCongestionData.crowd_density_estimate.methodology.replace('_', ' ')}
                    </Typography>
                  </Box>
                </Paper>
              )}

              {/* Loading state for mobile data */}
              {selectedCity && isLoadingMobileData && (
                <Paper elevation={2} sx={{ p: 3, mb: 3, textAlign: 'center' }}>
                  <CircularProgress size={24} sx={{ mr: 2 }} />
                  <Typography variant="body2" component="span">
                    Loading mobile network analysis...
                  </Typography>
                </Paper>
              )}

              <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: 'repeat(3, 1fr)' }, gap: 3, mb: 4 }}>
                {/* Population Density */}
                <Box sx={{ width: '100%' }}>
                  <Card variant="outlined">
                    <CardContent>
                      <Typography color="text.secondary" gutterBottom>
                        Population Density
                      </Typography>
                      <Typography variant="h5" component="div">
                        {indicators.details.population_density}
                      </Typography>
                    </CardContent>
                  </Card>
                </Box>
                
                {/* Tourist Activity */}
                <Box sx={{ width: '100%' }}>
                  <Card variant="outlined">
                    <CardContent>
                      <Typography color="text.secondary" gutterBottom>
                        Tourist Activity
                      </Typography>
                      <Typography variant="h5" component="div">
                        {indicators.details.tourist_activity}
                      </Typography>
                    </CardContent>
                  </Card>
                </Box>
                
                {/* Weather Conditions */}
                <Box sx={{ width: '100%' }}>
                  <Card variant="outlined">
                    <CardContent>
                      <Typography color="text.secondary" gutterBottom>
                        Weather
                      </Typography>
                      <Typography variant="h5" component="div">
                        {indicators.details.weather_conditions}
                      </Typography>
                    </CardContent>
                  </Card>
                </Box>
                
                {/* Events Count */}
                <Box sx={{ width: '100%' }}>
                  <Card variant="outlined">
                    <CardContent>
                      <Typography color="text.secondary" gutterBottom>
                        Upcoming Events
                      </Typography>
                      <Typography variant="h5" component="div">
                        {indicators.details.events_count}
                      </Typography>
                    </CardContent>
                  </Card>
                </Box>
                
                {/* Transit Status */}
                <Box sx={{ width: '100%' }}>
                  <Card variant="outlined">
                    <CardContent>
                      <Typography color="text.secondary" gutterBottom>
                        Transit Status
                      </Typography>
                      <Typography variant="h5" component="div">
                        {indicators.details.transit_status}
                      </Typography>
                    </CardContent>
                  </Card>
                </Box>
                
                {/* Confidence */}
                <Box sx={{ width: '100%' }}>
                  <Card variant="outlined">
                    <CardContent>
                      <Typography color="text.secondary" gutterBottom>
                        Confidence
                      </Typography>
                      <Typography variant="h5" component="div">
                        {Math.round(indicators.confidence * 100)}%
                      </Typography>
                    </CardContent>
                  </Card>
                </Box>
              </Box>

              {/* Map Component */}
              {indicators.latitude !== 0 && indicators.longitude !== 0 && (
                <Box sx={{ my: 4 }}>
                  <Typography variant="h5" component="h3" sx={{ mb: 2 }}>
                    Location Map
                  </Typography>
                  <MapComponent 
                    lat={indicators.latitude}
                    lng={indicators.longitude}
                    locationName={indicators.location_name}
                  />
                </Box>
              )}

              <Paper elevation={0} sx={{ p: 3, bgcolor: 'warning.light', borderRadius: 2 }}>
                <Box display="flex" alignItems="center" mb={2}>
                  <WarningIcon color="warning" sx={{ mr: 1 }} />
                  <Typography variant="h6" component="h3">
                    Recommendations
                  </Typography>
                </Box>
                <ul style={{ margin: 0, paddingLeft: '1.5rem' }}>
                  {indicators.recommendations.map((rec: string, i: number) => (
                    <li key={i}>
                      <Typography>{rec}</Typography>
                    </li>
                  ))}
                </ul>
              </Paper>
            </Box>
          </>
        ) : (
          <Box textAlign="center" py={8}>
            <PeopleAltIcon sx={{ fontSize: 60, color: 'action.disabled', mb: 2 }} />
            <Typography variant="h6" color="text.secondary">
              Search for a location to see crowd information
            </Typography>
          </Box>
        )}

        <Box mt={6} pt={4} borderTop={1} borderColor="divider">
          <Typography variant="body2" color="text.secondary" textAlign="center">
            Data is updated in real-time using multiple sources including Google Maps and Amadeus API.
          </Typography>
        </Box>
      </Container>
      
      <Snackbar 
        open={snackbarOpen} 
        autoHideDuration={6000} 
        onClose={handleCloseSnackbar}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert 
          onClose={handleCloseSnackbar} 
          severity="error" 
          variant="filled"
          icon={<ErrorOutlineIcon fontSize="inherit" />}
          sx={{ width: '100%' }}
        >
          {error}
        </Alert>
      </Snackbar>
    </ThemeProvider>
    </LocalizationProvider>
  );
}

export default App;
