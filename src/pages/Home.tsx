import { useState, useCallback } from "react";
import DashboardLayout, {
  type DashboardTab,
} from "@/components/dashboard/DashboardLayout";
import LearnView from "@/components/dashboard/LearnView";
import MemoryView from "@/components/dashboard/MemoryView";
import LessonsView from "@/components/dashboard/LessonsView";
import QuizView from "@/components/dashboard/QuizView";
import { type Lesson } from "@/lib/store";

const Home = () => {
  const [activeTab, setActiveTab] = useState<DashboardTab>("learn");
  const [currentLesson, setCurrentLesson] = useState<Lesson | null>(null);

  const [refreshKey, setRefreshKey] = useState(0);

  const handleLessonGenerated = useCallback((lesson: Lesson) => {
    setCurrentLesson(lesson);
    setRefreshKey((k) => k + 1);
  }, []);

  const handleSelectLesson = useCallback(
    (lesson: Lesson) => {
      setCurrentLesson(lesson);
      setActiveTab("learn");
    },
    []
  );

  const handleMemoryLessonGenerated = useCallback(
    (lesson: Lesson) => {
      handleLessonGenerated(lesson);
      setActiveTab("learn");
    },
    [handleLessonGenerated]
  );

  return (
    <DashboardLayout activeTab={activeTab} onTabChange={setActiveTab}>
      {activeTab === "learn" && (
        <LearnView
          currentLesson={currentLesson}
          onLessonGenerated={handleLessonGenerated}
        />
      )}
      {activeTab === "memory" && (
        <MemoryView onLessonGenerated={handleMemoryLessonGenerated} />
      )}
      {activeTab === "lessons" && (
        <LessonsView
          key={refreshKey}
          onSelectLesson={handleSelectLesson}
        />
      )}
      {activeTab === "quiz" && <QuizView key={refreshKey} />}
    </DashboardLayout>
  );
};

export default Home;
