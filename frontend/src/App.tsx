import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "@/components/Layout";
import { AuthProvider } from "@/lib/auth";
import { AdminPage } from "@/pages/AdminPage";
import { AnnouncementsPage } from "@/pages/AnnouncementsPage";
import { CalendarPage } from "@/pages/CalendarPage";
import { ClubsPage } from "@/pages/ClubsPage";
import { ForgotPasswordPage } from "@/pages/ForgotPasswordPage";
import { HomePage } from "@/pages/HomePage";
import { LoginPage } from "@/pages/LoginPage";
import { NotificationsPage } from "@/pages/NotificationsPage";
import { PrivacyPage } from "@/pages/PrivacyPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { RegisterPage } from "@/pages/RegisterPage";
import { ResetPasswordPage } from "@/pages/ResetPasswordPage";
import { ResourcesPage } from "@/pages/ResourcesPage";
import { SearchPage } from "@/pages/SearchPage";
import { TimetablePage } from "@/pages/TimetablePage";
import { VerifyEmailPage } from "@/pages/VerifyEmailPage";

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/emploi-du-temps" element={<TimetablePage />} />
            <Route path="/annonces" element={<AnnouncementsPage />} />
            <Route path="/calendrier" element={<CalendarPage />} />
            <Route path="/ressources" element={<ResourcesPage />} />
            <Route path="/clubs" element={<ClubsPage />} />
            <Route path="/notifications" element={<NotificationsPage />} />
            <Route path="/recherche" element={<SearchPage />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="/connexion" element={<LoginPage />} />
            <Route path="/inscription" element={<RegisterPage />} />
            <Route path="/verifier-email" element={<VerifyEmailPage />} />
            <Route path="/mot-de-passe-oublie" element={<ForgotPasswordPage />} />
            <Route path="/reinitialiser-mot-de-passe" element={<ResetPasswordPage />} />
            <Route path="/profil" element={<ProfilePage />} />
            <Route path="/confidentialite" element={<PrivacyPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
