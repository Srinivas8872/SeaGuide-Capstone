import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import App from '../App'
import FloatingAIAssistant from '../components/FloatingAIAssistant'
import ProtectedRoute from '../components/ProtectedRoute'
import RoleRoute from '../components/RoleRoute'
import { AuthProvider } from '../context/AuthContext'
import AdminAIMetricsPage from '../pages/AdminAIMetricsPage'
import AdminDashboardPage from '../pages/AdminDashboardPage'
import AgentAssistantPage from '../pages/AgentAssistantPage'
import AIAssistantPage from '../pages/AIAssistantPage'
import AttendanceDashboardPage from '../pages/AttendanceDashboardPage'
import HandsOnPage from '../pages/HandsOnPage'
import HRAIQuizDraftsPage from '../pages/HRAIQuizDraftsPage'
import HRAssignModulePage from '../pages/HRAssignModulePage'
import HRAttendanceDashboardPage from '../pages/HRAttendanceDashboardPage'
import HRAttemptDetailPage from '../pages/HRAttemptDetailPage'
import HRDashboardPage from '../pages/HRDashboardPage'
import HREmployeeAttendancePage from '../pages/HREmployeeAttendancePage'
import HREmployeeResultsPage from '../pages/HREmployeeResultsPage'
import HRModuleFormPage from '../pages/HRModuleFormPage'
import HRTimesheetDashboardPage from '../pages/HRTimesheetDashboardPage'
import HRTimesheetReviewPage from '../pages/HRTimesheetReviewPage'
import LearningDashboardPage from '../pages/LearningDashboardPage'
import LoginPage from '../pages/LoginPage'
import ModuleDetailPage from '../pages/ModuleDetailPage'
import QuizPage from '../pages/QuizPage'
import QuizResultsPage from '../pages/QuizResultsPage'
import RegisterPage from '../pages/RegisterPage'
import TheoryPage from '../pages/TheoryPage'
import TimesheetDashboardPage from '../pages/TimesheetDashboardPage'
import TimesheetDetailPage from '../pages/TimesheetDetailPage'

function AppRouter() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route
            path="/"
            element={
              <ProtectedRoute>
                <App />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <RoleRoute allowedRoles={['Admin']}>
                <AdminDashboardPage />
              </RoleRoute>
            }
          />

          {/* Employee Learning Routes */}
          <Route
            path="/learning"
            element={
              <ProtectedRoute>
                <LearningDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/learning/modules/:moduleId"
            element={
              <ProtectedRoute>
                <ModuleDetailPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/learning/modules/:moduleId/theory"
            element={
              <ProtectedRoute>
                <TheoryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/learning/modules/:moduleId/hands-on"
            element={
              <ProtectedRoute>
                <HandsOnPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/learning/modules/:moduleId/quiz"
            element={
              <ProtectedRoute>
                <QuizPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/learning/modules/:moduleId/results"
            element={
              <ProtectedRoute>
                <QuizResultsPage />
              </ProtectedRoute>
            }
          />

          {/* HR / Admin Learning Routes */}
          <Route
            path="/hr/learning"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HRDashboardPage />
              </RoleRoute>
            }
          />
          <Route
            path="/hr/learning/new"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HRModuleFormPage />
              </RoleRoute>
            }
          />
          <Route
            path="/hr/learning/:moduleId/edit"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HRModuleFormPage />
              </RoleRoute>
            }
          />
          <Route
            path="/hr/learning/:moduleId/assign"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HRAssignModulePage />
              </RoleRoute>
            }
          />
          <Route
            path="/hr/learning/employees/:employeeId/results"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HREmployeeResultsPage />
              </RoleRoute>
            }
          />
          <Route
            path="/hr/learning/employees/:employeeId/attempts/:attemptId"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HRAttemptDetailPage />
              </RoleRoute>
            }
          />

          {/* Attendance & Work Management Routes */}
          <Route
            path="/attendance"
            element={
              <ProtectedRoute>
                <AttendanceDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/hr/attendance"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HRAttendanceDashboardPage />
              </RoleRoute>
            }
          />
          <Route
            path="/hr/attendance/employees/:employeeId"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HREmployeeAttendancePage />
              </RoleRoute>
            }
          />

          {/* Daily Timesheet Routes */}
          <Route
            path="/timesheets"
            element={
              <ProtectedRoute>
                <TimesheetDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/timesheets/:timesheetId"
            element={
              <ProtectedRoute>
                <TimesheetDetailPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/hr/timesheets"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HRTimesheetDashboardPage />
              </RoleRoute>
            }
          />
          <Route
            path="/hr/timesheets/:timesheetId"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HRTimesheetReviewPage />
              </RoleRoute>
            }
          />

          {/* AI & RAG Routes */}
          <Route
            path="/assistant"
            element={
              <ProtectedRoute>
                <AIAssistantPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/agent"
            element={
              <ProtectedRoute>
                <AgentAssistantPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/hr/ai-quiz"
            element={
              <RoleRoute allowedRoles={['HR', 'Admin']}>
                <HRAIQuizDraftsPage />
              </RoleRoute>
            }
          />
          <Route
            path="/admin/ai-metrics"
            element={
              <RoleRoute allowedRoles={['Admin']}>
                <AdminAIMetricsPage />
              </RoleRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        <FloatingAIAssistant />
      </BrowserRouter>
    </AuthProvider>
  )
}

export default AppRouter
