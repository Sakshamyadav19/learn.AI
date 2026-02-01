import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Sparkles,
  BookOpen,
  Brain,
  Database,
  Menu,
  X,
  LogOut,
} from "lucide-react";
import { clearAuth, getAuth } from "@/lib/auth";

export type DashboardTab = "learn" | "memory" | "lessons" | "quiz";

interface NavItem {
  id: DashboardTab;
  label: string;
  icon: React.ReactNode;
}

const navItems: NavItem[] = [
  { id: "learn", label: "Learn", icon: <Sparkles className="w-5 h-5" /> },
  { id: "memory", label: "Memory", icon: <Database className="w-5 h-5" /> },
  { id: "lessons", label: "Lessons", icon: <BookOpen className="w-5 h-5" /> },
  { id: "quiz", label: "Quiz", icon: <Brain className="w-5 h-5" /> },
];

interface DashboardLayoutProps {
  activeTab: DashboardTab;
  onTabChange: (tab: DashboardTab) => void;
  children: React.ReactNode;
}

const DashboardLayout = ({
  activeTab,
  onTabChange,
  children,
}: DashboardLayoutProps) => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();
  const auth = getAuth();
  const userEmail = auth?.email || "";

  const handleLogout = () => {
    clearAuth();
    navigate("/");
  };

  return (
    <div className="min-h-screen bg-[#F8F7F4] flex">
      {/* Desktop Sidebar */}
      <aside className="hidden md:flex md:flex-col md:w-60 md:fixed md:inset-y-0 bg-[#1C1917] border-r border-[#2A2725]">
        {/* Logo */}
        <div className="flex items-center h-16 px-6 border-b border-[#2A2725]">
          <span className="font-bold text-xl text-white">Learn.AI</span>
        </div>

        {/* Nav Items */}
        <nav className="flex-1 px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onTabChange(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-[#FE5C02] text-white"
                    : "text-white/60 hover:text-white hover:bg-white/10"
                }`}
              >
                {item.icon}
                {item.label}
              </button>
            );
          })}
        </nav>

        {/* User section */}
        <div className="px-3 py-4 border-t border-[#2A2725]">
          {userEmail && (
            <p className="text-xs text-white/50 truncate px-3 mb-2">
              {userEmail}
            </p>
          )}
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-white/60 hover:text-white hover:bg-white/10 transition-colors"
          >
            <LogOut className="w-5 h-5" />
            Logout
          </button>
        </div>
      </aside>

      {/* Mobile Top Bar */}
      <div className="md:hidden fixed top-0 left-0 right-0 z-40 h-14 bg-[#1C1917] border-b border-[#2A2725] flex items-center justify-between px-4">
        <span className="font-bold text-lg text-white">Learn.AI</span>
        <button
          onClick={() => setSidebarOpen(!sidebarOpen)}
          className="p-2 text-white"
        >
          {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Mobile Sidebar Overlay */}
      {sidebarOpen && (
        <div className="md:hidden fixed inset-0 z-30">
          <div
            className="absolute inset-0 bg-black/30"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="absolute left-0 top-14 bottom-0 w-60 bg-[#1C1917] border-r border-[#2A2725] flex flex-col">
            <nav className="flex-1 px-3 py-4 space-y-1">
              {navItems.map((item) => {
                const isActive = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      onTabChange(item.id);
                      setSidebarOpen(false);
                    }}
                    className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                      isActive
                        ? "bg-[#FE5C02] text-white"
                        : "text-white/60 hover:text-white hover:bg-white/10"
                    }`}
                  >
                    {item.icon}
                    {item.label}
                  </button>
                );
              })}
            </nav>
            <div className="px-3 py-4 border-t border-[#2A2725]">
              {userEmail && (
                <p className="text-xs text-white/50 truncate px-3 mb-2">
                  {userEmail}
                </p>
              )}
              <button
                onClick={handleLogout}
                className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-white/60 hover:text-white hover:bg-white/10 transition-colors"
              >
                <LogOut className="w-5 h-5" />
                Logout
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* Main Content */}
      <main className="flex-1 md:ml-60">
        {/* Spacer for mobile top bar */}
        <div className="h-14 md:h-0" />
        <div className="p-4 md:p-6 lg:p-8 overflow-y-auto min-h-[calc(100vh-3.5rem)] md:min-h-screen">
          {children}
        </div>
        {/* Spacer for mobile bottom tab bar */}
        <div className="h-16 md:h-0" />
      </main>

      {/* Mobile Bottom Tab Bar */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 z-40 h-16 bg-[#1C1917] border-t border-[#2A2725] flex items-center justify-around">
        {navItems.map((item) => {
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onTabChange(item.id)}
              className={`flex flex-col items-center gap-0.5 px-3 py-1 transition-colors ${
                isActive ? "text-[#FE5C02]" : "text-white/40"
              }`}
            >
              {item.icon}
              <span className="text-[10px] font-medium">{item.label}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
};

export default DashboardLayout;
