import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { isAuthenticated, clearAuth } from "@/lib/auth";
import { verifyToken } from "@/lib/api";

interface ProtectedRouteProps {
  children: React.ReactNode;
}

const ProtectedRoute = ({ children }: ProtectedRouteProps) => {
  const navigate = useNavigate();
  const [verified, setVerified] = useState(false);

  useEffect(() => {
    if (!isAuthenticated()) {
      navigate("/");
      return;
    }

    verifyToken().then((valid) => {
      if (!valid) {
        clearAuth();
        navigate("/");
      } else {
        setVerified(true);
      }
    });
  }, [navigate]);

  if (!verified) {
    return null;
  }

  return <>{children}</>;
};

export default ProtectedRoute;
