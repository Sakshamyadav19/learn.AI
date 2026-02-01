import { useState, useMemo } from "react";
import VideoFrame from "@/components/VideoFrame";
import LessonInput from "@/components/LessonInput";
import TakeQuizButton from "@/components/TakeQuizButton";
import QuizPanel, {
  QuizSubmissionData,
  QuizQuestion,
} from "@/components/QuizPanel";
import {
  generateQuiz,
  recordLessonComplete,
  recordQuizSubmit,
  generateEnhancedLesson,
} from "@/lib/api";
import { getUserEmail } from "@/lib/auth";
import { ingestQuiz, queryFastino } from "@/lib/fastino";
import {
  saveLesson,
  saveQuizResult,
  type Lesson,
  type StoredQuizResult,
} from "@/lib/store";
import { toast } from "sonner";

interface LearnViewProps {
  currentLesson: Lesson | null;
  onLessonGenerated: (lesson: Lesson) => void;
}

const LearnView = ({ currentLesson, onLessonGenerated }: LearnViewProps) => {
  const [showQuiz, setShowQuiz] = useState(false);
  const [currentNarration, setCurrentNarration] = useState<string | null>(null);
  const [isGeneratingQuiz, setIsGeneratingQuiz] = useState(false);
  const [quizQuestions, setQuizQuestions] = useState<QuizQuestion[]>([]);
  const [quizSummary, setQuizSummary] = useState<string | null>(null);
  const [isLoadingSummary, setIsLoadingSummary] = useState(false);

  const handleGenerateLesson = async (
    topic: string,
    options?: {
      use_notion?: boolean;
      use_drive?: boolean;
    }
  ): Promise<string | null> => {
    try {
      const lessonData = await generateEnhancedLesson({
        userInput: topic,
        use_notion: options?.use_notion,
        use_drive: options?.use_drive,
      });
      const newLesson: Lesson = {
        id: Date.now(),
        title: lessonData.topic,
        topic: lessonData.topic,
        segments: lessonData.segments,
        createdAt: new Date().toISOString(),
      };

      saveLesson(newLesson);
      onLessonGenerated(newLesson);
      return null;
    } catch (error) {
      return error instanceof Error
        ? error.message
        : "Failed to generate lesson. Please try again.";
    }
  };

  const handleTakeQuiz = async () => {
    if (!currentLesson) {
      toast.error("Please generate a lesson first");
      return;
    }

    setIsGeneratingQuiz(true);
    try {
      const quizData = await generateQuiz(currentLesson.topic);
      if (quizData.questions && quizData.questions.length > 0) {
        setQuizQuestions(quizData.questions);
        setShowQuiz(true);
      } else {
        toast.error("No questions found in quiz response");
      }
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "Failed to generate quiz";
      toast.error(errorMessage);
    } finally {
      setIsGeneratingQuiz(false);
    }
  };

  const handleQuizSubmit = async (quizData: QuizSubmissionData[]) => {
    const correctCount = quizData.filter((q) => q.verdict === "correct").length;
    const total = quizData.length;
    const topic = currentLesson?.topic || "Unknown";

    const result: StoredQuizResult = {
      id: Date.now(),
      lessonId: currentLesson?.id ?? null,
      topic,
      score: correctCount,
      total,
      answers: quizData.map((q) => ({
        question: q.question,
        correct: q.verdict === "correct",
      })),
      createdAt: new Date().toISOString(),
    };
    saveQuizResult(result);

    // Record quiz result to learning memory (MongoDB)
    const wrongQuestions = quizData
      .filter((q) => q.verdict === "wrong")
      .map((q) => ({
        question: q.question,
        correct_answer: q.answer,
        user_answer: q.user_answer,
      }));

    try {
      await recordQuizSubmit({
        topic,
        score: correctCount,
        total,
        wrong_questions: wrongQuestions,
      });
    } catch (error) {
      console.warn("Learning memory quiz submission error:", error);
    }

    const user_id = getUserEmail();

    if (user_id && topic) {
      for (const questionData of quizData) {
        try {
          await ingestQuiz(user_id, { topic, ...questionData });
        } catch (error) {
          console.warn("Fastino quiz ingestion error:", error);
        }
      }

      setIsLoadingSummary(true);
      setQuizSummary(null);
      try {
        const question = `In 2-3 lines tell me about the weak points and the topics to focus on from the previous quizes related to ${topic}.`;
        const summary = await queryFastino(user_id, question, false);
        if (summary) {
          setQuizSummary(summary);
        }
      } catch (error) {
        console.warn("Fastino query error:", error);
      } finally {
        setIsLoadingSummary(false);
      }
    }
  };

  const handleCloseQuiz = () => {
    setShowQuiz(false);
    setQuizQuestions([]);
    setQuizSummary(null);
    setIsLoadingSummary(false);
  };

  const handleLessonComplete = async (topic: string) => {
    // Record lesson completion to learning memory
    try {
      await recordLessonComplete(topic);
      console.log("Lesson completion recorded for topic:", topic);
    } catch (error) {
      console.warn("Failed to record lesson completion:", error);
    }
  };

  const videoLesson = useMemo(
    () =>
      currentLesson
        ? { ...currentLesson, createdAt: new Date(currentLesson.createdAt) }
        : null,
    [currentLesson]
  );

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-[#1C1917]">Learn</h1>
        <p className="text-[#78716C] mt-1">Enter a topic and generate a lesson</p>
      </div>

      <VideoFrame 
        lesson={videoLesson} 
        onNarrationChange={setCurrentNarration}
        onLessonComplete={handleLessonComplete}
      />

      {currentNarration && (
        <div className="w-full text-[#1C1917] text-sm md:text-base text-center px-4">
          {currentNarration}
        </div>
      )}

      {!showQuiz ? (
        <>
          <LessonInput onGenerate={handleGenerateLesson} />
          {currentLesson && (
            <div className="flex justify-center">
              <TakeQuizButton
                onClick={handleTakeQuiz}
                disabled={isGeneratingQuiz}
              />
            </div>
          )}
        </>
      ) : (
        currentLesson &&
        quizQuestions.length > 0 && (
          <QuizPanel
            lesson={videoLesson}
            questions={quizQuestions}
            onSubmit={handleQuizSubmit}
            onClose={handleCloseQuiz}
            summary={quizSummary}
            isLoadingSummary={isLoadingSummary}
          />
        )
      )}
    </div>
  );
};

export default LearnView;
