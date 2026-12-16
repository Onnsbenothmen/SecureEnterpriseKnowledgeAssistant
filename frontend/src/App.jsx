import { Suspense, lazy } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import ProtectedRoute from './components/ProtectedRoute'
import { Loading } from './components/ui'
import { AuthProvider } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import MainLayout from './layouts/MainLayout'
import Login from './pages/Login'

const Dashboard = lazy(() => import('./pages/Dashboard'))
const Assistant = lazy(() => import('./pages/Assistant'))
const DocumentLibrary = lazy(() => import('./pages/DocumentLibrary'))
const DocumentDetails = lazy(() => import('./pages/DocumentDetails'))
const UploadDocuments = lazy(() => import('./pages/UploadDocuments'))
const AccessControl = lazy(() => import('./pages/AccessControl'))
const UserManagement = lazy(() => import('./pages/UserManagement'))
const AuditLogs = lazy(() => import('./pages/AuditLogs'))
const Evaluation = lazy(() => import('./pages/Evaluation'))
const Settings = lazy(() => import('./pages/Settings'))
const HowItWorks = lazy(() => import('./pages/HowItWorks'))

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Suspense fallback={<Loading label="Chargement de l'interface…" />}>
            <Routes>
              <Route path="/login" element={<Login />} />
              <Route
                element={
                  <ProtectedRoute>
                    <MainLayout />
                  </ProtectedRoute>
                }
              >
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/assistant" element={<Assistant />} />
                <Route path="/documents" element={<DocumentLibrary />} />
                <Route path="/documents/:id" element={<DocumentDetails />} />
                <Route path="/upload" element={<UploadDocuments />} />
                <Route path="/access" element={<AccessControl />} />
                <Route path="/users" element={<UserManagement />} />
                <Route path="/audit" element={<AuditLogs />} />
                <Route path="/evaluation" element={<Evaluation />} />
                <Route path="/settings" element={<Settings />} />
                <Route path="/how" element={<HowItWorks />} />
              </Route>
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  )
}
