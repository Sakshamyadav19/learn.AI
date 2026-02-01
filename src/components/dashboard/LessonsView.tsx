import { BookOpen, Clock, Layers } from "lucide-react";
import { getLessons, type Lesson } from "@/lib/store";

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

interface LessonsViewProps {
  onSelectLesson: (lesson: Lesson) => void;
}

const LessonsView = ({ onSelectLesson }: LessonsViewProps) => {
  const lessons = getLessons().sort(
    (a, b) =>
      new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
  );

  if (lessons.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <div className="w-20 h-20 rounded-full bg-[#FFF3ED] flex items-center justify-center mb-6">
          <BookOpen className="w-8 h-8 text-[#FE5C02]" />
        </div>
        <h2 className="text-xl font-semibold text-[#1C1917] mb-2">
          No lessons yet
        </h2>
        <p className="text-[#78716C] max-w-sm">
          Go to the Learn tab to generate your first lesson!
        </p>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-[#1C1917]">Your Lessons</h1>
        <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-semibold bg-[#FE5C02] text-white">
          {lessons.length}
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {lessons.map((lesson) => (
          <button
            key={lesson.id}
            onClick={() => onSelectLesson(lesson)}
            className="bg-white rounded-2xl border border-[#E7E5E4] p-5 text-left shadow-elegant hover:shadow-elegant-hover hover:-translate-y-0.5 hover:border-[#FE5C02]/40 transition-all"
          >
            <h3 className="font-semibold text-[#1C1917] mb-2 truncate">
              {lesson.title}
            </h3>

            <span className="inline-block px-2.5 py-0.5 rounded-full text-xs font-medium bg-[#FE5C02] text-white mb-3">
              {lesson.topic}
            </span>

            <div className="flex items-center gap-4 text-xs text-[#A8A29E]">
              <span className="flex items-center gap-1">
                <Clock className="w-3.5 h-3.5" />
                {timeAgo(lesson.createdAt)}
              </span>
              <span className="flex items-center gap-1">
                <Layers className="w-3.5 h-3.5" />
                {lesson.segments.length} segment
                {lesson.segments.length !== 1 ? "s" : ""}
              </span>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
};

export default LessonsView;
