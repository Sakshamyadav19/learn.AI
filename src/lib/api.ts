// API Service Module - Calls backend API for lesson generation + auth + saved posts
import { getToken, getUserEmail } from "./auth";

const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

// ---------- Types ----------

export interface LessonSegment {
  segment_id: number;
  imageUrl: string | null;
  audioUrl?: string;
  audioBase64?: string;
  narration: string;
  duration?: number;
}

export interface LessonData {
  topic: string;
  segments: LessonSegment[];
}

export interface QuizQuestion {
  id: number;
  question: string;
  options: string[];
  correctAnswer: number;
}

export interface QuizData {
  questions: QuizQuestion[];
}

export interface SavedPost {
  id: string;  // MongoDB ObjectId as string
  platform: string | null;
  original_url: string | null;
  content: string;
  author_name: string | null;
  author_handle: string | null;
  thread_id: string | null;
  saved_at: string;
}

// ---------- Helpers ----------

function authHeaders(): Record<string, string> {
  const token = getToken();
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

// ---------- Auth ----------

export async function signupUser(body: {
  email: string;
  password: string;
  name: string;
  major?: string;
  occupation?: string;
  portfolio_url?: string;
}): Promise<{ access_token: string; user_id: string; email: string; name: string }> {
  const res = await fetch(`${BACKEND_URL}/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Signup failed" }));
    throw new Error(err.detail || "Signup failed");
  }
  return res.json();
}

export async function loginUser(
  email: string,
  password: string
): Promise<{ access_token: string; user_id: string; email: string; name: string }> {
  const formBody = new URLSearchParams();
  formBody.append("username", email);
  formBody.append("password", password);

  const res = await fetch(`${BACKEND_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: formBody.toString(),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Login failed" }));
    throw new Error(err.detail || "Invalid email or password");
  }
  return res.json();
}

export async function verifyToken(): Promise<boolean> {
  const token = getToken();
  if (!token) return false;
  try {
    const res = await fetch(`${BACKEND_URL}/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return res.ok;
  } catch {
    return false;
  }
}

// ---------- Saved Posts ----------

export async function fetchSavedPosts(): Promise<SavedPost[]> {
  const res = await fetch(`${BACKEND_URL}/saved-posts`, {
    headers: authHeaders(),
  });
  if (!res.ok) throw new Error("Failed to fetch saved posts");
  return res.json();
}

export async function deleteSavedPost(id: string): Promise<void> {
  const res = await fetch(`${BACKEND_URL}/saved-posts/${id}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!res.ok) throw new Error("Failed to delete post");
}

// ---------- Lesson Generation ----------

export async function generateLesson(userPrompt: string): Promise<LessonData> {
  const apiUrl = `${BACKEND_URL}/generateLesson`;

  const userEmail = getUserEmail();

  const payload: { userInput: string; user_id?: string } = {
    userInput: userPrompt,
  };

  if (userEmail) {
    payload.user_id = userEmail;
  }

  const response = await fetch(apiUrl, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ error: "Unknown error" }));
    const errorMessage =
      errorData.error || errorData.detail || `HTTP ${response.status}: ${response.statusText}`;
    throw new Error(errorMessage);
  }

  const data: LessonData = await response.json();

  if (!data.topic || !data.segments || !Array.isArray(data.segments)) {
    throw new Error("Invalid response from backend: missing topic or segments");
  }

  const validatedSegments = data.segments.map((segment) => ({
    ...segment,
    audioBase64: segment.audioBase64 || "",
  }));

  return { topic: data.topic, segments: validatedSegments };
}

// ---------- Quiz Generation ----------

export async function generateQuiz(userPrompt: string): Promise<QuizData> {
  const apiUrl = `${BACKEND_URL}/generateQuiz`;

  const userEmail = getUserEmail();

  const payload: { userInput: string; user_id?: string } = {
    userInput: userPrompt,
  };

  if (userEmail) {
    payload.user_id = userEmail;
  }

  const response = await fetch(apiUrl, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ error: "Unknown error" }));
    const errorMessage =
      errorData.error || errorData.detail || `HTTP ${response.status}: ${response.statusText}`;
    throw new Error(errorMessage);
  }

  const data: QuizData = await response.json();

  if (!data.questions || !Array.isArray(data.questions) || data.questions.length === 0) {
    throw new Error("Invalid response from backend: missing or empty questions array");
  }

  return data;
}

// ---------- Learning Memory ----------

export interface WrongQuestion {
  question: string;
  correct_answer: string;
  user_answer: string;
}

export interface QuizSubmitData {
  topic: string;
  score: number;
  total: number;
  wrong_questions: WrongQuestion[];
}

export async function recordLessonComplete(
  topic: string,
  summary?: string | null
): Promise<boolean> {
  try {
    const res = await fetch(`${BACKEND_URL}/lesson/complete`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({ topic, summary: summary || null }),
    });
    if (!res.ok) {
      console.warn("Failed to record lesson completion");
      return false;
    }
    return true;
  } catch (error) {
    console.warn("Error recording lesson completion:", error);
    return false;
  }
}

export async function recordQuizSubmit(data: QuizSubmitData): Promise<boolean> {
  try {
    const res = await fetch(`${BACKEND_URL}/quiz/submit`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      console.warn("Failed to record quiz submission");
      return false;
    }
    return true;
  } catch (error) {
    console.warn("Error recording quiz submission:", error);
    return false;
  }
}

export interface WeakTopic {
  topic: string;
  avg_pct: number;
  count: number;
}

export async function getWeakTopics(): Promise<WeakTopic[]> {
  try {
    const res = await fetch(`${BACKEND_URL}/learning/weak-topics`, {
      headers: authHeaders(),
    });
    if (!res.ok) return [];
    const data = await res.json();
    return data.weak_topics || [];
  } catch {
    return [];
  }
}

export interface LearningHistoryItem {
  id: string;
  topic: string;
  summary?: string;
  score?: number;
  total?: number;
  completed_at: string | null;
}

export async function getLearningHistory(): Promise<{
  lessons: LearningHistoryItem[];
  quizzes: LearningHistoryItem[];
}> {
  try {
    const res = await fetch(`${BACKEND_URL}/learning/history`, {
      headers: authHeaders(),
    });
    if (!res.ok) return { lessons: [], quizzes: [] };
    return res.json();
  } catch {
    return { lessons: [], quizzes: [] };
  }
}

// ---------- Document Upload (RAG Pipeline) ----------

export interface BatchUploadResponse {
  success: boolean;
  queued: number;
  total: number;
  message: string;
}

export interface SourcesStatus {
  pending: number;
  processing: number;
  done: number;
  error: number;
}

export async function batchUploadSources(files: File[]): Promise<BatchUploadResponse> {
  if (files.length === 0) {
    throw new Error("No files provided");
  }
  if (files.length > 5) {
    throw new Error("Maximum 5 files allowed");
  }

  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }

  const token = getToken();
  const headers: Record<string, string> = {};
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${BACKEND_URL}/sources/batch-upload`, {
    method: "POST",
    headers,
    body: formData,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Upload failed" }));
    throw new Error(err.detail || "Upload failed");
  }

  return res.json();
}

export async function addUrlSource(url: string, topic?: string): Promise<BatchUploadResponse> {
  const res = await fetch(`${BACKEND_URL}/sources/url`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ url, topic }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Failed to add URL" }));
    throw new Error(err.detail || "Failed to add URL");
  }

  return res.json();
}

export async function getSourcesStatus(): Promise<SourcesStatus> {
  try {
    const res = await fetch(`${BACKEND_URL}/sources/status`, {
      headers: authHeaders(),
    });
    if (!res.ok) return { pending: 0, processing: 0, done: 0, error: 0 };
    return res.json();
  } catch {
    return { pending: 0, processing: 0, done: 0, error: 0 };
  }
}

// ---------- Integrations (Notion, Drive) ----------

export interface IntegrationsStatus {
  notion: boolean;
  google_drive: boolean;
}

export async function getIntegrations(): Promise<IntegrationsStatus> {
  try {
    const res = await fetch(`${BACKEND_URL}/integrations`, {
      headers: authHeaders(),
    });
    if (!res.ok) return { notion: false, google_drive: false };
    return res.json();
  } catch {
    return { notion: false, google_drive: false };
  }
}

export async function connectNotion(): Promise<string | null> {
  try {
    const res = await fetch(`${BACKEND_URL}/integrations/notion/connect`, {
      headers: authHeaders(),
    });
    if (!res.ok) return null;
    const data = await res.json();
    return data.auth_url || null;
  } catch {
    return null;
  }
}

export async function disconnectNotion(): Promise<boolean> {
  try {
    const res = await fetch(`${BACKEND_URL}/integrations/notion`, {
      method: "DELETE",
      headers: authHeaders(),
    });
    return res.ok;
  } catch {
    return false;
  }
}

export async function connectDrive(): Promise<string | null> {
  try {
    const res = await fetch(`${BACKEND_URL}/integrations/drive/connect`, {
      headers: authHeaders(),
    });
    if (!res.ok) return null;
    const data = await res.json();
    return data.auth_url || null;
  } catch {
    return null;
  }
}

export async function disconnectDrive(): Promise<boolean> {
  try {
    const res = await fetch(`${BACKEND_URL}/integrations/drive`, {
      method: "DELETE",
      headers: authHeaders(),
    });
    return res.ok;
  } catch {
    return false;
  }
}

// ---------- Enhanced Lesson Generation ----------

export interface EnhancedLessonRequest {
  userInput: string;
  use_notion?: boolean;
  use_drive?: boolean;
}

export async function generateEnhancedLesson(request: EnhancedLessonRequest): Promise<LessonData> {
  const apiUrl = `${BACKEND_URL}/generateLesson`;

  const response = await fetch(apiUrl, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ error: "Unknown error" }));
    const errorMessage =
      errorData.error || errorData.detail || `HTTP ${response.status}: ${response.statusText}`;
    throw new Error(errorMessage);
  }

  const data: LessonData = await response.json();

  if (!data.topic || !data.segments || !Array.isArray(data.segments)) {
    throw new Error("Invalid response from backend: missing topic or segments");
  }

  const validatedSegments = data.segments.map((segment) => ({
    ...segment,
    audioBase64: segment.audioBase64 || "",
  }));

  return { topic: data.topic, segments: validatedSegments };
}
