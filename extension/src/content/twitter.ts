import { SavedItem } from "../types";

console.log("Rex: Twitter content script loaded");

// Extract tweet data from a tweet element
function extractTweetData(tweetElement: Element): SavedItem | null {
  try {
    // Get tweet text
    const tweetTextElement = tweetElement.querySelector('[data-testid="tweetText"]');
    const content = tweetTextElement?.textContent || "";

    if (!content.trim()) {
      console.log("Rex: No content found in tweet");
      return null;
    }

    // Get author info from the tweet
    const userNameElement = tweetElement.querySelector('[data-testid="User-Name"]');
    const authorName = userNameElement?.querySelector("a span")?.textContent || null;

    // Get handle - look for the @ mention
    const allSpans = userNameElement?.querySelectorAll("span") || [];
    let authorHandle: string | null = null;
    allSpans.forEach(span => {
      const text = span.textContent || "";
      if (text.startsWith("@")) {
        authorHandle = text.substring(1);
      }
    });

    // Get tweet URL from time element's parent link
    const timeElement = tweetElement.querySelector("time");
    const tweetLink = timeElement?.closest("a");
    const tweetUrl = tweetLink?.getAttribute("href") || window.location.href;
    const fullUrl = tweetUrl.startsWith("http") ? tweetUrl : `https://twitter.com${tweetUrl}`;

    console.log("Rex: Extracted tweet data", { content: content.substring(0, 50), authorHandle, fullUrl });

    return {
      platform: "twitter",
      original_url: fullUrl,
      content,
      author_name: authorName,
      author_handle: authorHandle,
      thread_id: null,
    };
  } catch (error) {
    console.error("Rex: Error extracting tweet data:", error);
    return null;
  }
}

// Create save button
function createSaveButton(): HTMLButtonElement {
  const button = document.createElement("button");
  button.className = "rex-save-btn";
  button.innerHTML = `
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
      <path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path>
    </svg>
  `;
  button.title = "Save to Rex";
  button.style.cssText = `
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 8px;
    margin-left: 4px;
    background: transparent;
    border: none;
    border-radius: 50%;
    cursor: pointer;
    color: rgb(83, 100, 113);
    transition: all 0.2s ease;
  `;
  return button;
}

// Add save button to tweet
function addSaveButtonToTweet(tweetElement: Element): void {
  // Check if button already exists
  if (tweetElement.querySelector(".rex-save-btn")) {
    return;
  }

  // Find the action bar (where like, retweet buttons are)
  const actionBar = tweetElement.querySelector('[role="group"]');
  if (!actionBar) {
    return;
  }

  const button = createSaveButton();

  button.addEventListener("mouseover", () => {
    button.style.background = "rgba(29, 155, 240, 0.1)";
    button.style.color = "#1d9bf0";
  });

  button.addEventListener("mouseout", () => {
    if (!button.classList.contains("rex-saved")) {
      button.style.background = "transparent";
      button.style.color = "rgb(83, 100, 113)";
    }
  });

  button.addEventListener("click", async (e) => {
    e.preventDefault();
    e.stopPropagation();

    const data = extractTweetData(tweetElement);
    if (!data) {
      showNotification("Could not extract tweet data", "error");
      return;
    }

    button.style.opacity = "0.5";
    button.style.cursor = "wait";

    try {
      const response = await chrome.runtime.sendMessage({
        type: "SAVE_CONTENT",
        data,
      });

      button.style.opacity = "1";
      button.style.cursor = "pointer";

      if (response.success) {
        button.classList.add("rex-saved");
        button.style.color = "#1d9bf0";
        (button.querySelector("svg") as SVGElement).style.fill = "#1d9bf0";
        showNotification("Saved to Rex!", "success");
      } else {
        showNotification(response.error || "Failed to save", "error");
      }
    } catch (err) {
      button.style.opacity = "1";
      button.style.cursor = "pointer";
      showNotification("Failed to save - are you logged in?", "error");
    }
  });

  actionBar.appendChild(button);
  console.log("Rex: Added save button to tweet");
}

// Show notification
function showNotification(message: string, type: "success" | "error"): void {
  const existing = document.querySelector(".rex-notification");
  if (existing) {
    existing.remove();
  }

  const notification = document.createElement("div");
  notification.className = `rex-notification rex-notification-${type}`;
  notification.textContent = message;
  notification.style.cssText = `
    position: fixed;
    bottom: 20px;
    right: 20px;
    padding: 12px 24px;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 500;
    z-index: 10000;
    color: white;
    background: ${type === "success" ? "#22c55e" : "#ef4444"};
    animation: rex-slide-in 0.3s ease;
  `;
  document.body.appendChild(notification);

  setTimeout(() => {
    notification.remove();
  }, 3000);
}

// Initialize
function init(): void {
  console.log("Rex: Initializing Twitter content script");

  // Observe for new tweets
  const observer = new MutationObserver((mutations) => {
    for (const mutation of mutations) {
      if (mutation.type === "childList") {
        mutation.addedNodes.forEach((node) => {
          if (node instanceof Element) {
            // Find tweets in the added content
            const tweets = node.querySelectorAll('article[data-testid="tweet"]');
            tweets.forEach(addSaveButtonToTweet);

            // Check if the node itself is a tweet
            if (node.matches && node.matches('article[data-testid="tweet"]')) {
              addSaveButtonToTweet(node);
            }
          }
        });
      }
    }
  });

  observer.observe(document.body, {
    childList: true,
    subtree: true,
  });

  // Add buttons to existing tweets
  const existingTweets = document.querySelectorAll('article[data-testid="tweet"]');
  console.log(`Rex: Found ${existingTweets.length} existing tweets`);
  existingTweets.forEach(addSaveButtonToTweet);
}

// Run when DOM is ready
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
