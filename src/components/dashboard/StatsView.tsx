import { BookOpen, Brain, Target, Layers } from "lucide-react";
import {
  getStats,
  getRecentActivity,
  type DashboardStats,
  type ActivityItem,
} from "@/lib/store";
import { getAuth } from "@/lib/auth";

function timeAgo(dateStr: string): string {
  const now = Date.now();
  const then = new Date(dateStr).getTime();
  const diff = now - then;
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "Just now";
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days}d ago`;
  return new Date(dateStr).toLocaleDateString();
}

const StatCard = ({
  icon,
  value,
  label,
  accentColor,
  iconBg,
}: {
  icon: React.ReactNode;
  value: string | number;
  label: string;
  accentColor: string;
  iconBg: string;
}) => (
  <div className={`bg-white rounded-2xl border border-[#E7E5E4] p-5 shadow-elegant border-l-4`} style={{ borderLeftColor: accentColor }}>
    <div className="flex items-center gap-3 mb-3">
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${iconBg}`}>
        {icon}
      </div>
    </div>
    <p className="text-4xl font-extrabold text-[#1C1917]">{value}</p>
    <p className="text-sm text-[#78716C] mt-1">{label}</p>
  </div>
);

const StatsView = () => {
  const stats: DashboardStats = getStats();
  const activity: ActivityItem[] = getRecentActivity();
  const auth = getAuth();
  const userName = auth?.name || "Learner";
  const today = new Date().toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });

  const isEmpty = stats.totalLessons === 0 && stats.totalQuizzes === 0;

  if (isEmpty) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <div className="w-24 h-24 rounded-full bg-[#FFF3ED] flex items-center justify-center mb-6">
          <BarChart3Icon />
        </div>
        <h2 className="text-2xl font-bold text-[#1C1917] mb-2">
          No stats yet
        </h2>
        <p className="text-[#78716C] text-base max-w-sm">
          Start learning to see your stats. Head over to the Learn tab to
          generate your first lesson!
        </p>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-[#1C1917]">
          Welcome back, <span className="text-[#FE5C02]">{userName}</span>
        </h1>
        <p className="text-[#78716C] mt-1">{today} — here's your progress overview</p>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          icon={<BookOpen className="w-5 h-5" />}
          value={stats.totalLessons}
          label="Total Lessons"
          accentColor="#FE5C02"
          iconBg="bg-[#FFF3ED] text-[#FE5C02]"
        />
        <StatCard
          icon={<Brain className="w-5 h-5" />}
          value={stats.totalQuizzes}
          label="Total Quizzes"
          accentColor="#3B82F6"
          iconBg="bg-blue-50 text-blue-600"
        />
        <StatCard
          icon={<Target className="w-5 h-5" />}
          value={`${stats.averageScore}%`}
          label="Average Score"
          accentColor="#16A34A"
          iconBg="bg-green-50 text-green-600"
        />
        <StatCard
          icon={<Layers className="w-5 h-5" />}
          value={stats.uniqueTopics}
          label="Topics Learned"
          accentColor="#8B5CF6"
          iconBg="bg-purple-50 text-purple-600"
        />
      </div>

      {/* Recent Activity */}
      <div>
        <h2 className="text-xl font-bold text-[#1C1917] mb-4">
          Recent Activity
        </h2>
        <div className="bg-white rounded-2xl border border-[#E7E5E4] shadow-elegant divide-y divide-[#E7E5E4]">
          {activity.map((item) => (
            <div
              key={`${item.type}-${item.id}`}
              className="flex items-center gap-4 px-5 py-4 hover:bg-[#F8F7F4] transition-colors"
            >
              <div
                className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                  item.type === "lesson"
                    ? "bg-[#FFF3ED] text-[#FE5C02]"
                    : "bg-blue-50 text-blue-600"
                }`}
              >
                {item.type === "lesson" ? (
                  <BookOpen className="w-5 h-5" />
                ) : (
                  <Brain className="w-5 h-5" />
                )}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-[#1C1917] truncate">
                  {item.type === "lesson"
                    ? `Completed lesson: ${item.topic}`
                    : `Quiz: ${item.topic}`}
                </p>
                {item.type === "quiz" && (
                  <p className="text-xs text-[#78716C]">
                    Score: {item.score}/{item.total}
                  </p>
                )}
              </div>
              <span className="text-xs text-[#A8A29E] whitespace-nowrap">
                {timeAgo(item.createdAt)}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

function BarChart3Icon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width="32"
      height="32"
      viewBox="0 0 24 24"
      fill="none"
      stroke="#FE5C02"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M3 3v18h18" />
      <path d="M18 17V9" />
      <path d="M13 17V5" />
      <path d="M8 17v-3" />
    </svg>
  );
}

export default StatsView;
