import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import Layout from './components/Layout';
import { ProtectedRoute } from './components/ProtectedRoute';

import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import DashboardPage from './pages/DashboardPage';
import ChatbotPage from './pages/ChatbotPage';
import VoiceAssistantPage from './pages/VoiceAssistantPage';
import DiseaseDetectionPage from './pages/DiseaseDetectionPage';
import WeatherPage from './pages/WeatherPage';
import CropRecommendationPage from './pages/CropRecommendationPage';
import GovernmentSchemesPage from './pages/GovernmentSchemesPage';
import DailyUpdatesPage from './pages/DailyUpdatesPage';
import NotificationCenterPage from './pages/NotificationCenterPage';
import ChatHistoryPage from './pages/ChatHistoryPage';
import FarmerProfilePage from './pages/FarmerProfilePage';
import AdminDashboardPage from './pages/AdminDashboardPage';
import AdminMonitoringPage from './pages/AdminMonitoringPage';

function WithLayout({ children }) {
  return <Layout>{children}</Layout>;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route
            path="/dashboard"
            element={
              <WithLayout>
                <DashboardPage />
              </WithLayout>
            }
          />
          <Route
            path="/chatbot"
            element={
              <WithLayout>
                <ChatbotPage />
              </WithLayout>
            }
          />
          <Route
            path="/voice"
            element={
              <WithLayout>
                <VoiceAssistantPage />
              </WithLayout>
            }
          />
          <Route
            path="/disease-detection"
            element={
              <WithLayout>
                <DiseaseDetectionPage />
              </WithLayout>
            }
          />
          <Route
            path="/treatment-recommendations"
            element={<Navigate to="/disease-detection" replace />}
          />
          <Route
            path="/weather"
            element={
              <WithLayout>
                <WeatherPage />
              </WithLayout>
            }
          />
          <Route
            path="/crop-recommendation"
            element={
              <WithLayout>
                <CropRecommendationPage />
              </WithLayout>
            }
          />
          <Route
            path="/schemes"
            element={
              <WithLayout>
                <GovernmentSchemesPage />
              </WithLayout>
            }
          />
          <Route
            path="/government-updates"
            element={
              <WithLayout>
                <DailyUpdatesPage />
              </WithLayout>
            }
          />
          <Route
            path="/notifications"
            element={
              <WithLayout>
                <NotificationCenterPage />
              </WithLayout>
            }
          />
          <Route
            path="/chat-history"
            element={
              <WithLayout>
                <ProtectedRoute>
                  <ChatHistoryPage />
                </ProtectedRoute>
              </WithLayout>
            }
          />
          <Route
            path="/profile"
            element={
              <WithLayout>
                <ProtectedRoute>
                  <FarmerProfilePage />
                </ProtectedRoute>
              </WithLayout>
            }
          />
          <Route
            path="/admin"
            element={
              <WithLayout>
                <ProtectedRoute adminOnly>
                  <AdminDashboardPage />
                </ProtectedRoute>
              </WithLayout>
            }
          />
          <Route
            path="/admin/monitoring"
            element={
              <WithLayout>
                <ProtectedRoute adminOnly>
                  <AdminMonitoringPage />
                </ProtectedRoute>
              </WithLayout>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
