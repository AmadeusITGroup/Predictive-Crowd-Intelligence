import React, { ReactNode } from 'react';
import { Outlet } from 'react-router-dom';
import { Box, AppBar, Toolbar, Typography, Container, CssBaseline } from '@mui/material';
import { styled } from '@mui/material/styles';

const MainContent = styled('main')(({ theme }) => ({
  flexGrow: 1,
  padding: theme.spacing(3),
  marginTop: theme.spacing(8), // Account for app bar
  [theme.breakpoints.down('sm')]: {
    padding: theme.spacing(2),
  },
}));

interface MainLayoutProps {
  children?: ReactNode;
}

const MainLayout: React.FC<MainLayoutProps> = ({ children }) => {
  return (
    <Box sx={{ display: 'flex', minHeight: '100vh', flexDirection: 'column' }}>
      <CssBaseline />
      <AppBar position="fixed" sx={{ zIndex: (theme) => theme.zIndex.drawer + 1 }}>
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            Predictive Crowd Intelligence
          </Typography>
        </Toolbar>
      </AppBar>
      <Toolbar /> {/* This creates space below the app bar */}
      <MainContent>
        <Container maxWidth="lg">
          {children || <Outlet />}
        </Container>
      </MainContent>
      <Box component="footer" sx={{ py: 3, px: 2, mt: 'auto', backgroundColor: (theme) => theme.palette.grey[200] }}>
        <Container maxWidth="lg">
          <Typography variant="body2" color="text.secondary" align="center">
            © {new Date().getFullYear()} Predictive Crowd Intelligence
          </Typography>
        </Container>
      </Box>
    </Box>
  );
};

export default MainLayout;
