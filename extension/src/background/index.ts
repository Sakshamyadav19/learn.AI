import { API_URL } from "../config";
import { SavedItem, AuthState } from "../types";

// Get auth state from storage
async function getAuthState(): Promise<AuthState> {
  const result = await chrome.storage.local.get(["token", "email"]);
  return {
    token: result.token || null,
    email: result.email || null,
  };
}

// Save content to API
async function saveContent(item: SavedItem): Promise<{ success: boolean; error?: string }> {
  const auth = await getAuthState();

  if (!auth.token) {
    return { success: false, error: "Not logged in" };
  }

  try {
    const response = await fetch(`${API_URL}/save/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${auth.token}`,
      },
      body: JSON.stringify(item),
    });

    if (!response.ok) {
      const error = await response.json();
      return { success: false, error: error.detail || "Failed to save" };
    }

    return { success: true };
  } catch (error) {
    return { success: false, error: "Network error" };
  }
}

// Login
async function login(
  email: string,
  password: string
): Promise<{ success: boolean; error?: string }> {
  try {
    const formData = new URLSearchParams();
    formData.append("username", email);
    formData.append("password", password);

    const response = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      headers: {
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json();
      return { success: false, error: error.detail || "Login failed" };
    }

    const data = await response.json();
    await chrome.storage.local.set({
      token: data.access_token,
      email: email,
    });

    return { success: true };
  } catch (error) {
    return { success: false, error: "Network error" };
  }
}

// Logout
async function logout(): Promise<void> {
  await chrome.storage.local.remove(["token", "email"]);
}

// Message handler
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "SAVE_CONTENT") {
    saveContent(message.data).then(sendResponse);
    return true; // Keep channel open for async response
  }

  if (message.type === "LOGIN") {
    login(message.email, message.password).then(sendResponse);
    return true;
  }

  if (message.type === "LOGOUT") {
    logout().then(() => sendResponse({ success: true }));
    return true;
  }

  if (message.type === "GET_AUTH_STATE") {
    getAuthState().then(sendResponse);
    return true;
  }
});
