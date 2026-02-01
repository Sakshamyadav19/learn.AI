// localStorage persistence layer for Learn.AI dashboard
import { LessonSegment } from "./api";

// ─── Types ───────────────────────────────────────────────────────────────────

export interface Lesson {
  id: number;
  title: string;
  topic: string;
  segments: LessonSegment[];
  createdAt: string; // ISO string for serialization
}

export interface StoredQuizResult {
  id: number;
  lessonId: number | null;
  topic: string;
  score: number;
  total: number;
  answers: { question: string; correct: boolean }[];
  createdAt: string; // ISO string
}

export interface DashboardStats {
  totalLessons: number;
  totalQuizzes: number;
  averageScore: number; // 0-100 percentage
  uniqueTopics: number;
}

export type ActivityItem =
  | { type: "lesson"; id: number; topic: string; createdAt: string }
  | { type: "quiz"; id: number; topic: string; score: number; total: number; createdAt: string };

// ─── Storage Keys ────────────────────────────────────────────────────────────

const LESSONS_KEY = "learnai_lessons";
const QUIZ_RESULTS_KEY = "learnai_quiz_results";

// ─── Lessons ─────────────────────────────────────────────────────────────────

export function getLessons(): Lesson[] {
  try {
    const raw = localStorage.getItem(LESSONS_KEY);
    if (!raw) return [];
    return JSON.parse(raw) as Lesson[];
  } catch {
    return [];
  }
}

export function saveLesson(lesson: Lesson): void {
  const lessons = getLessons();

  // Strip heavy media data to stay within localStorage limits.
  // audioBase64 and base64 data-URI images are only needed for the
  // current playback session (kept in memory), not for persistence.
  const lightLesson: Lesson = {
    ...lesson,
    segments: lesson.segments.map((seg) => ({
      ...seg,
      audioBase64: undefined,
      imageUrl: seg.imageUrl?.startsWith("data:") ? null : seg.imageUrl,
    })),
  };

  // Avoid duplicates by id
  const existing = lessons.findIndex((l) => l.id === lesson.id);
  if (existing >= 0) {
    lessons[existing] = lightLesson;
  } else {
    lessons.push(lightLesson);
  }

  try {
    localStorage.setItem(LESSONS_KEY, JSON.stringify(lessons));
  } catch {
    // If still over quota, drop the oldest lesson and retry once
    if (lessons.length > 1) {
      lessons.shift();
      try {
        localStorage.setItem(LESSONS_KEY, JSON.stringify(lessons));
      } catch {
        // Give up silently — the lesson is still playable in memory
      }
    }
  }
}

export function deleteLesson(id: number): void {
  const lessons = getLessons().filter((l) => l.id !== id);
  localStorage.setItem(LESSONS_KEY, JSON.stringify(lessons));
}

// ─── Quiz Results ────────────────────────────────────────────────────────────

export function getQuizResults(): StoredQuizResult[] {
  try {
    const raw = localStorage.getItem(QUIZ_RESULTS_KEY);
    if (!raw) return [];
    return JSON.parse(raw) as StoredQuizResult[];
  } catch {
    return [];
  }
}

export function saveQuizResult(result: StoredQuizResult): void {
  const results = getQuizResults();
  results.push(result);
  localStorage.setItem(QUIZ_RESULTS_KEY, JSON.stringify(results));
}

// ─── Stats ───────────────────────────────────────────────────────────────────

export function getStats(): DashboardStats {
  const lessons = getLessons();
  const quizzes = getQuizResults();

  const totalLessons = lessons.length;
  const totalQuizzes = quizzes.length;

  const averageScore =
    totalQuizzes > 0
      ? Math.round(
          (quizzes.reduce((sum, q) => sum + (q.score / q.total) * 100, 0) /
            totalQuizzes)
        )
      : 0;

  const topicSet = new Set<string>();
  lessons.forEach((l) => topicSet.add(l.topic.toLowerCase()));
  quizzes.forEach((q) => topicSet.add(q.topic.toLowerCase()));

  return {
    totalLessons,
    totalQuizzes,
    averageScore,
    uniqueTopics: topicSet.size,
  };
}

// ─── Recent Activity ─────────────────────────────────────────────────────────

export function getRecentActivity(limit = 8): ActivityItem[] {
  const lessons = getLessons();
  const quizzes = getQuizResults();

  const items: ActivityItem[] = [
    ...lessons.map(
      (l): ActivityItem => ({
        type: "lesson",
        id: l.id,
        topic: l.topic,
        createdAt: l.createdAt,
      })
    ),
    ...quizzes.map(
      (q): ActivityItem => ({
        type: "quiz",
        id: q.id,
        topic: q.topic,
        score: q.score,
        total: q.total,
        createdAt: q.createdAt,
      })
    ),
  ];

  // Sort by date descending
  items.sort(
    (a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
  );

  return items.slice(0, limit);
}
