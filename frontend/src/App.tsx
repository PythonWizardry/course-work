import { Navigate, Route, Routes } from 'react-router';

import { useAuth } from './auth/AuthContext.ts';
import { RequireAuth } from './auth/RequireAuth.tsx';
import { FullPageLoader } from './components/FullPageLoader.tsx';
import { AppLayout } from './layout/AppLayout.tsx';
import { homePath } from './layout/navigation.ts';
import { GradebooksPage } from './pages/admin/GradebooksPage.tsx';
import { GroupsPage } from './pages/admin/GroupsPage.tsx';
import { SchedulePage } from './pages/admin/SchedulePage.tsx';
import { SettingsPage } from './pages/admin/SettingsPage.tsx';
import { StudentsPage } from './pages/admin/StudentsPage.tsx';
import { SubjectsPage } from './pages/admin/SubjectsPage.tsx';
import { TeachersPage } from './pages/admin/TeachersPage.tsx';
import { LoginPage } from './pages/auth/LoginPage.tsx';
import { MySchedulePage } from './pages/MySchedulePage.tsx';
import { PlaceholderPage } from './pages/PlaceholderPage.tsx';
import { DebtsPage } from './pages/student/DebtsPage.tsx';
import { GradesPage } from './pages/student/GradesPage.tsx';
import { ProfilePage } from './pages/student/ProfilePage.tsx';
import { GradebookPage } from './pages/teacher/GradebookPage.tsx';

/** "/" and unknown URLs: the user's home page, or the login page. */
function HomeRedirect() {
  const { user, isLoading } = useAuth();
  if (isLoading) {
    return <FullPageLoader />;
  }
  return <Navigate to={user ? homePath(user.role) : '/login'} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route element={<RequireAuth roles={['ADMIN']} />}>
            <Route path="/admin/groups" element={<GroupsPage />} />
            <Route path="/admin/subjects" element={<SubjectsPage />} />
            <Route path="/admin/teachers" element={<TeachersPage />} />
            <Route path="/admin/students" element={<StudentsPage />} />
            <Route path="/admin/schedule" element={<SchedulePage />} />
            <Route path="/admin/gradebooks" element={<GradebooksPage />} />
            <Route path="/admin/reports" element={<PlaceholderPage title="Reports" phase={13} />} />
            <Route path="/admin/settings" element={<SettingsPage />} />
          </Route>

          <Route element={<RequireAuth roles={['TEACHER']} />}>
            <Route path="/teacher/schedule" element={<MySchedulePage secondLine="group" />} />
            <Route path="/teacher/gradebook" element={<GradebookPage />} />
          </Route>

          <Route element={<RequireAuth roles={['STUDENT']} />}>
            <Route path="/student/profile" element={<ProfilePage />} />
            <Route path="/student/grades" element={<GradesPage />} />
            <Route path="/student/debts" element={<DebtsPage />} />
            <Route path="/student/schedule" element={<MySchedulePage secondLine="teacher" />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<HomeRedirect />} />
    </Routes>
  );
}
