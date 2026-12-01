import type { ComponentType, ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import Home from "../../pages/Home";
import UnifiedDetection from "../../pages/UnifiedDetection";
import Classes from "../../pages/Classes";
import Detections from "../../pages/Detections";
import Profile from "../../pages/Profile";
import ChangePassword from "../../pages/ChangePassword";
import RoadDamageDashboard from "../../pages/RoadDamageDashboard";
import RoadDamageUpload from "../../pages/RoadDamageUpload";
import RoadDamageCamera from "../../pages/RoadDamageCamera";
import RoadDamageCameraSessions from "../../pages/RoadDamageCameraSessions";
import RoadDamageVideoDetail from "../../pages/RoadDamageVideoDetail";
import RoadDamageFrames from "../../pages/RoadDamageFrames";
import RoadDamageFrameDetail from "../../pages/RoadDamageFrameDetail";
import RoadDamageAdminUsers from "../../pages/RoadDamageAdminUsers";
import MaintenanceMap from "../../pages/MaintenanceMap";
import { StreetSignsAdmin, StreetSignsCamera, StreetSignsDashboard, StreetSignsFrameDetail, StreetSignsFrames, StreetSignsSessions, StreetSignsVideoDetail, StreetSignsVideos } from "../../pages/StreetSigns";
import { StreetSignClassDetections, StreetSignClasses } from "../../pages/StreetSignClasses";

type RouteGuardProps = { children: ReactNode };

type AppRoutesProps = {
  WelcomeScreen: ComponentType;
  LoginScreen: ComponentType;
  SignupScreen: ComponentType;
  ForgotPasswordScreen: ComponentType;
  ResetPasswordScreen: ComponentType;
  ProtectedApp: ComponentType<RouteGuardProps>;
  AdminProtectedApp: ComponentType<RouteGuardProps>;
};

export default function AppRoutes({ WelcomeScreen, LoginScreen, SignupScreen, ForgotPasswordScreen, ResetPasswordScreen, ProtectedApp, AdminProtectedApp }: AppRoutesProps) {
  const protectedPage = (page: ReactNode) => <ProtectedApp>{page}</ProtectedApp>;
  const adminPage = (page: ReactNode) => <AdminProtectedApp>{page}</AdminProtectedApp>;

  return <Routes>
    <Route path="/" element={<WelcomeScreen />} />
    <Route path="/login" element={<LoginScreen />} />
    <Route path="/signup" element={<SignupScreen />} />
    <Route path="/forgot-password" element={<ForgotPasswordScreen />} />
    <Route path="/reset-password" element={<ResetPasswordScreen />} />
    <Route path="/profile" element={protectedPage(<Profile />)} />
    <Route path="/change-password" element={protectedPage(<ChangePassword />)} />
    <Route path="/app" element={protectedPage(<Home />)} />
    <Route path="/detect" element={protectedPage(<UnifiedDetection />)} />
    <Route path="/maintenance/map" element={protectedPage(<MaintenanceMap />)} />
    <Route path="/street-signs/classes" element={protectedPage(<StreetSignClasses />)} />
    <Route path="/road-damage/classes" element={protectedPage(<Classes domain="road-damage" />)} />
    <Route path="/street-signs/classes/:classId" element={protectedPage(<StreetSignClassDetections />)} />
    <Route path="/street-signs/dashboard" element={protectedPage(<StreetSignsDashboard />)} />
    <Route path="/street-signs/videos" element={protectedPage(<StreetSignsVideos />)} />
    <Route path="/street-signs/upload" element={protectedPage(<StreetSignsVideos />)} />
    <Route path="/street-signs/videos/:videoId" element={protectedPage(<StreetSignsVideoDetail />)} />
    <Route path="/street-signs/frames" element={protectedPage(<StreetSignsFrames />)} />
    <Route path="/street-signs/frames/:frameId" element={protectedPage(<StreetSignsFrameDetail />)} />
    <Route path="/street-signs/camera" element={protectedPage(<StreetSignsCamera />)} />
    <Route path="/street-signs/camera/sessions" element={protectedPage(<StreetSignsSessions />)} />
    <Route path="/street-signs/admin/users" element={adminPage(<StreetSignsAdmin />)} />
    <Route path="/road-damage/classes/:classId" element={protectedPage(<Detections domain="road-damage" />)} />
    <Route path="/road-damage/dashboard" element={protectedPage(<RoadDamageDashboard />)} />
    <Route path="/road-damage/videos" element={protectedPage(<RoadDamageUpload />)} />
    <Route path="/road-damage/upload" element={protectedPage(<RoadDamageUpload />)} />
    <Route path="/road-damage/videos/:videoId" element={protectedPage(<RoadDamageVideoDetail />)} />
    <Route path="/road-damage/frames" element={protectedPage(<RoadDamageFrames />)} />
    <Route path="/road-damage/frames/:frameId" element={protectedPage(<RoadDamageFrameDetail />)} />
    <Route path="/road-damage/camera" element={protectedPage(<RoadDamageCamera />)} />
    <Route path="/road-damage/camera/sessions" element={protectedPage(<RoadDamageCameraSessions />)} />
    <Route path="/road-damage/admin/users" element={adminPage(<RoadDamageAdminUsers />)} />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>;
}
