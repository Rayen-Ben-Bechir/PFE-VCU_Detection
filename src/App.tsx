import AppRoutes from "./app/routes/AppRoutes";
import { AdminProtectedApp, ProtectedApp } from "./features/auth/ui/AuthGuards";
import { ForgotPasswordScreen, LoginScreen, ResetPasswordScreen, SignupScreen, WelcomeScreen } from "./features/auth/ui/AuthScreens";

/** Application composition root. Feature screens and route declarations live outside this file. */
export default function App() {
  return <AppRoutes
    WelcomeScreen={WelcomeScreen}
    LoginScreen={LoginScreen}
    SignupScreen={SignupScreen}
    ForgotPasswordScreen={ForgotPasswordScreen}
    ResetPasswordScreen={ResetPasswordScreen}
    ProtectedApp={ProtectedApp}
    AdminProtectedApp={AdminProtectedApp}
  />;
}
