import { useState } from "react";
import { Brain, CheckCircle, XCircle, ChevronDown, ChevronUp } from "lucide-react";
import { Button } from "@/components/ui/button";
import QuizPanel, {
  QuizSubmissionData,
  QuizQuestion,
} from "@/components/QuizPanel";
import { generateQuiz } from "@/lib/api";
import { getUserEmail } from "@/lib/auth";
import { ingestQuiz, queryFastino } from "@/lib/fastino";
import {
  getLessons,
  getQuizResults,
  saveQuizResult,
  type Lesson,
  type StoredQuizResult,
} from "@/lib/store";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { Loader2 } from "lucide-react";

type SubTab = "take" | "history" | "stats";

const QuizView = () => {
  const [subTab, setSubTab] = useState<SubTab>("take");
  const [quizQuestions, setQuizQuestions] = useState<QuizQuestion[]>([]);
  const [activeTopic, setActiveTopic] = useState<string>("");
  const [activeLesson, setActiveLesson] = useState<Lesson | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [customTopic, setCustomTopic] = useState("");
  const [quizSummary, setQuizSummary] = useState<string | null>(null);
  const [isLoadingSummary, setIsLoadingSummary] = useState(false);

  const lessons = getLessons().sort(
    (a, b) =>
      new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
  );

  const startQuiz = async (topic: string, lesson: Lesson | null) => {
    setIsGenerating(true);
    try {
      const quizData = await generateQuiz(topic);
      if (quizData.questions && quizData.questions.length > 0) {
        setQuizQuestions(quizData.questions);
        setActiveTopic(topic);
        setActiveLesson(lesson);
      } else {
        toast.error("No questions generated");
      }
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Failed to generate quiz"
      );
    } finally {
      setIsGenerating(false);
    }
  };

  const handleQuizSubmit = async (quizData: QuizSubmissionData[]) => {
    const correctCount = quizData.filter((q) => q.verdict === "correct").length;
    const total = quizData.length;

    const result: StoredQuizResult = {
      id: Date.now(),
      lessonId: activeLesson?.id ?? null,
      topic: activeTopic,
      score: correctCount,
      total,
      answers: quizData.map((q) => ({
        question: q.question,
        correct: q.verdict === "correct",
      })),
      createdAt: new Date().toISOString(),
    };
    saveQuizResult(result);

    // Ingest to Fastino
    const user_id = getUserEmail();
    if (user_id && activeTopic) {
      for (const questionData of quizData) {
        try {
          await ingestQuiz(user_id, { topic: activeTopic, ...questionData });
        } catch (error) {
          console.warn("Fastino quiz ingestion error:", error);
        }
      }

      setIsLoadingSummary(true);
      setQuizSummary(null);
      try {
        const question = `In 2-3 lines tell me about the weak points and the topics to focus on from the previous quizes related to ${activeTopic}.`;
        const summary = await queryFastino(user_id, question, false);
        if (summary) setQuizSummary(summary);
      } catch {
        // silent
      } finally {
        setIsLoadingSummary(false);
      }
    }
  };

  const handleCloseQuiz = () => {
    setQuizQuestions([]);
    setActiveTopic("");
    setActiveLesson(null);
    setQuizSummary(null);
    setIsLoadingSummary(false);
  };

  const handleCustomSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (customTopic.trim()) {
      startQuiz(customTopic.trim(), null);
      setCustomTopic("");
    }
  };

  // Build a lesson-like object for QuizPanel (it expects a lesson with title)
  const quizLesson = activeTopic
    ? {
        id: activeLesson?.id ?? 0,
        title: activeTopic,
        topic: activeTopic,
        segments: activeLesson?.segments ?? [],
        createdAt: new Date(),
      }
    : null;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <h1 className="text-3xl font-bold text-[#1C1917]">Quiz</h1>

      {/* Sub-tab bar */}
      <div className="flex gap-1 bg-[#1C1917] rounded-xl p-1">
        {(["take", "history", "stats"] as SubTab[]).map((tab) => (
          <button
            key={tab}
            onClick={() => setSubTab(tab)}
            className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition-colors ${
              subTab === tab
                ? "bg-[#FE5C02] text-white"
                : "text-white/60 hover:text-white"
            }`}
          >
            {tab === "take" ? "Take Quiz" : tab === "history" ? "History" : "Stats"}
          </button>
        ))}
      </div>

      {/* Take Quiz */}
      {subTab === "take" && (
        <>
          {quizQuestions.length > 0 && quizLesson ? (
            <QuizPanel
              lesson={quizLesson}
              questions={quizQuestions}
              onSubmit={handleQuizSubmit}
              onClose={handleCloseQuiz}
              summary={quizSummary}
              isLoadingSummary={isLoadingSummary}
            />
          ) : (
            <div className="space-y-6">
              {/* Custom topic */}
              <div className="bg-white rounded-2xl border border-[#E7E5E4] p-5 shadow-elegant">
                <h3 className="text-lg font-bold text-[#1C1917] mb-3">
                  Custom Topic
                </h3>
                <form
                  onSubmit={handleCustomSubmit}
                  className="flex gap-3"
                >
                  <Input
                    type="text"
                    placeholder="Enter a topic to quiz on..."
                    value={customTopic}
                    onChange={(e) => setCustomTopic(e.target.value)}
                    disabled={isGenerating}
                    className="flex-1 border-[#E7E5E4] focus:border-[#FE5C02] focus:ring-[#FE5C02]"
                  />
                  <Button
                    type="submit"
                    disabled={isGenerating || !customTopic.trim()}
                    style={{
                      backgroundColor:
                        isGenerating || !customTopic.trim()
                          ? "#cccccc"
                          : "#FE5C02",
                      color: "#FFFFFF",
                    }}
                    onMouseEnter={(e) => {
                      if (!isGenerating && customTopic.trim())
                        e.currentTarget.style.backgroundColor = "#E54D00";
                    }}
                    onMouseLeave={(e) => {
                      if (!isGenerating && customTopic.trim())
                        e.currentTarget.style.backgroundColor = "#FE5C02";
                    }}
                  >
                    {isGenerating ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Generating...
                      </>
                    ) : (
                      "Start Quiz"
                    )}
                  </Button>
                </form>
              </div>

              {/* Pick from lessons */}
              {lessons.length > 0 && (
                <div>
                  <h3 className="font-semibold text-[#1C1917] mb-3">
                    Or pick a lesson
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {lessons.map((lesson) => (
                      <button
                        key={lesson.id}
                        onClick={() => startQuiz(lesson.topic, lesson)}
                        disabled={isGenerating}
                        className="bg-white rounded-xl border border-[#E7E5E4] p-4 text-left hover:border-[#FE5C02]/40 hover:shadow-sm transition-all disabled:opacity-50"
                      >
                        <p className="font-medium text-[#1C1917] truncate">
                          {lesson.title}
                        </p>
                        <span className="inline-block mt-1 px-2 py-0.5 rounded-full text-xs bg-[#FFF3ED] text-[#FE5C02]">
                          {lesson.topic}
                        </span>
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {lessons.length === 0 && (
                <p className="text-center text-[#78716C] py-8">
                  No lessons yet. Enter a custom topic above or go to the Learn
                  tab first.
                </p>
              )}
            </div>
          )}
        </>
      )}

      {/* History */}
      {subTab === "history" && <QuizHistory />}

      {/* Stats */}
      {subTab === "stats" && <QuizStats />}
    </div>
  );
};

// ─── History Sub-view ────────────────────────────────────────────────────────

function QuizHistory() {
  const results = getQuizResults().sort(
    (a, b) =>
      new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
  );
  const [expandedId, setExpandedId] = useState<number | null>(null);

  if (results.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center">
        <div className="w-16 h-16 rounded-full bg-[#FFF3ED] flex items-center justify-center mb-4">
          <Brain className="w-7 h-7 text-[#FE5C02]" />
        </div>
        <h3 className="text-lg font-semibold text-[#1C1917] mb-1">
          No quiz history
        </h3>
        <p className="text-sm text-[#78716C]">
          Take a quiz to see your results here.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {results.map((r) => {
        const passed = r.score >= r.total / 2;
        const isExpanded = expandedId === r.id;
        return (
          <div
            key={r.id}
            className="bg-white rounded-xl border border-[#E7E5E4] overflow-hidden"
          >
            <button
              onClick={() => setExpandedId(isExpanded ? null : r.id)}
              className="w-full flex items-center justify-between px-5 py-4 text-left"
            >
              <div className="flex-1 min-w-0">
                <p className="font-medium text-[#1C1917] truncate">
                  {r.topic}
                </p>
                <p className="text-xs text-[#A8A29E] mt-0.5">
                  {new Date(r.createdAt).toLocaleDateString()}
                </p>
              </div>
              <div className="flex items-center gap-3 ml-3">
                <span className="text-sm font-semibold text-[#1C1917]">
                  {r.score}/{r.total}
                </span>
                <span
                  className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                    passed
                      ? "bg-green-50 text-[#16A34A]"
                      : "bg-red-50 text-[#DC2626]"
                  }`}
                >
                  {passed ? "Pass" : "Fail"}
                </span>
                {isExpanded ? (
                  <ChevronUp className="w-4 h-4 text-[#A8A29E]" />
                ) : (
                  <ChevronDown className="w-4 h-4 text-[#A8A29E]" />
                )}
              </div>
            </button>

            {isExpanded && (
              <div className="px-5 pb-4 border-t border-[#E7E5E4] pt-3 space-y-2">
                {r.answers.map((a, i) => (
                  <div key={i} className="flex items-start gap-2 text-sm">
                    {a.correct ? (
                      <CheckCircle className="w-4 h-4 text-[#16A34A] mt-0.5 shrink-0" />
                    ) : (
                      <XCircle className="w-4 h-4 text-[#DC2626] mt-0.5 shrink-0" />
                    )}
                    <span className="text-[#1C1917]">{a.question}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

// ─── Stats Sub-view ──────────────────────────────────────────────────────────

function QuizStats() {
  const results = getQuizResults();

  if (results.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center">
        <div className="w-16 h-16 rounded-full bg-[#FFF3ED] flex items-center justify-center mb-4">
          <Brain className="w-7 h-7 text-[#FE5C02]" />
        </div>
        <h3 className="text-lg font-semibold text-[#1C1917] mb-1">
          No quiz stats yet
        </h3>
        <p className="text-sm text-[#78716C]">
          Complete quizzes to see your statistics.
        </p>
      </div>
    );
  }

  const totalQuizzes = results.length;
  const overallAccuracy = Math.round(
    (results.reduce((s, r) => s + (r.score / r.total) * 100, 0) / totalQuizzes)
  );

  // Score distribution buckets: 0-20, 20-40, 40-60, 60-80, 80-100
  const buckets = [0, 0, 0, 0, 0];
  results.forEach((r) => {
    const pct = (r.score / r.total) * 100;
    const idx = Math.min(Math.floor(pct / 20), 4);
    buckets[idx]++;
  });
  const maxBucket = Math.max(...buckets, 1);
  const bucketLabels = ["0-20%", "20-40%", "40-60%", "60-80%", "80-100%"];

  // Weakest topics
  const topicScores: Record<string, { total: number; sum: number }> = {};
  results.forEach((r) => {
    const key = r.topic.toLowerCase();
    if (!topicScores[key]) topicScores[key] = { total: 0, sum: 0 };
    topicScores[key].total++;
    topicScores[key].sum += (r.score / r.total) * 100;
  });
  const weakest = Object.entries(topicScores)
    .map(([topic, { total, sum }]) => ({
      topic,
      avg: Math.round(sum / total),
    }))
    .sort((a, b) => a.avg - b.avg)
    .slice(0, 5);

  return (
    <div className="space-y-6">
      {/* Overview cards */}
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-white rounded-2xl border border-[#E7E5E4] p-5 text-center">
          <p className="text-4xl font-bold text-[#FE5C02]">{overallAccuracy}%</p>
          <p className="text-sm text-[#78716C] mt-1">Overall Accuracy</p>
        </div>
        <div className="bg-white rounded-2xl border border-[#E7E5E4] p-5 text-center">
          <p className="text-4xl font-bold text-[#1C1917]">{totalQuizzes}</p>
          <p className="text-sm text-[#78716C] mt-1">Quizzes Taken</p>
        </div>
      </div>

      {/* Score Distribution */}
      <div className="bg-white rounded-2xl border border-[#E7E5E4] p-5">
        <h3 className="font-semibold text-[#1C1917] mb-4">
          Score Distribution
        </h3>
        <div className="space-y-2">
          {buckets.map((count, i) => (
            <div key={i} className="flex items-center gap-3">
              <span className="text-xs text-[#78716C] w-16 text-right">
                {bucketLabels[i]}
              </span>
              <div className="flex-1 h-6 bg-[#F0EDE8] rounded-full overflow-hidden">
                <div
                  className="h-full bg-[#FE5C02] rounded-full transition-all"
                  style={{
                    width: `${(count / maxBucket) * 100}%`,
                  }}
                />
              </div>
              <span className="text-xs font-medium text-[#1C1917] w-6">
                {count}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Weakest Topics */}
      {weakest.length > 0 && (
        <div className="bg-white rounded-2xl border border-[#E7E5E4] p-5">
          <h3 className="font-semibold text-[#1C1917] mb-4">
            Topics to Improve
          </h3>
          <div className="space-y-3">
            {weakest.map((t) => (
              <div
                key={t.topic}
                className="flex items-center justify-between"
              >
                <span className="text-sm text-[#1C1917] capitalize truncate">
                  {t.topic}
                </span>
                <span
                  className={`text-sm font-medium ${
                    t.avg < 50 ? "text-[#DC2626]" : "text-[#78716C]"
                  }`}
                >
                  {t.avg}%
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default QuizView;
