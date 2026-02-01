export interface SavedItem {
  platform: "twitter" | "linkedin";
  original_url: string;
  content: string;
  author_name: string | null;
  author_handle: string | null;
  thread_id: string | null;
}

export interface AuthState {
  token: string | null;
  email: string | null;
}

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
}
