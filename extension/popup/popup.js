// DOM Elements
const loginView = document.getElementById("login-view");
const loggedInView = document.getElementById("logged-in-view");
const loginForm = document.getElementById("login-form");
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const loginBtn = document.getElementById("login-btn");
const errorMessage = document.getElementById("error-message");
const userEmail = document.getElementById("user-email");
const logoutBtn = document.getElementById("logout-btn");

// Check auth state on load
async function checkAuthState() {
  const response = await chrome.runtime.sendMessage({ type: "GET_AUTH_STATE" });

  if (response.token) {
    showLoggedInView(response.email);
  } else {
    showLoginView();
  }
}

// Show login view
function showLoginView() {
  loginView.classList.remove("hidden");
  loggedInView.classList.add("hidden");
}

// Show logged in view
function showLoggedInView(email) {
  loginView.classList.add("hidden");
  loggedInView.classList.remove("hidden");
  userEmail.textContent = email || "User";
}

// Show error
function showError(message) {
  errorMessage.textContent = message;
  errorMessage.classList.remove("hidden");
}

// Hide error
function hideError() {
  errorMessage.classList.add("hidden");
}

// Handle login
loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  hideError();

  const email = emailInput.value.trim();
  const password = passwordInput.value;

  if (!email || !password) {
    showError("Please fill in all fields");
    return;
  }

  loginBtn.disabled = true;
  loginBtn.textContent = "Signing in...";

  const response = await chrome.runtime.sendMessage({
    type: "LOGIN",
    email,
    password,
  });

  loginBtn.disabled = false;
  loginBtn.textContent = "Sign In";

  if (response.success) {
    showLoggedInView(email);
  } else {
    showError(response.error || "Login failed");
  }
});

// Handle logout
logoutBtn.addEventListener("click", async () => {
  await chrome.runtime.sendMessage({ type: "LOGOUT" });
  showLoginView();
  emailInput.value = "";
  passwordInput.value = "";
});

// Initialize
checkAuthState();
