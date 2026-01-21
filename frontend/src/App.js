import React from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';

function AppContent() {
  const { isAuthenticated, loading } = useAuth();
  const path = window.location.pathname;

  // wait for auth check to complete before rendering
  if (loading) {
    return <div className="loading">Loading...</div>;
  }

  // simple routing based on authentication state and url path
  // unauthenticated users see login/register pages
  if (!isAuthenticated) {
    if (path === '/register') {
      return <Register />;
    }
    // default to login for any other path when not authenticated
    return <Login />;
  }

  // authenticated users always see dashboard
  return <Dashboard />;
}

function App() {
  return (
    // wrap entire app with auth provider to make auth state global
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}

export default App;
