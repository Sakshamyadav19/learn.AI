import { SavedItem } from "../types";

console.log("Rex: LinkedIn content script loaded");

// Extract post data from a LinkedIn post element
function extractPostData(postElement: Element): SavedItem | null {
  try {
    // Get post text - try multiple selectors
    const contentSelectors = [
      '.feed-shared-update-v2__description',
      '.feed-shared-text',
      '.feed-shared-inline-show-more-text',
      '[data-ad-preview="message"]',
      '.break-words',
    ];

    let content = "";
    for (const selector of contentSelectors) {
      const el = postElement.querySelector(selector);
      if (el?.textContent?.trim()) {
        content = el.textContent.trim();
        break;
      }
    }

    if (!content) {
      console.log("Rex: No content found in LinkedIn post");
      return null;
    }

    // Get author info
    const authorSelectors = [
      '.update-components-actor__name',
      '.feed-shared-actor__name',
      '.feed-shared-actor__title',
    ];

    let authorName: string | null = null;
    for (const selector of authorSelectors) {
      const el = postElement.querySelector(selector);
      if (el?.textContent?.trim()) {
        authorName = el.textContent.trim().split('\n')[0].trim();
        break;
      }
    }

    // Get author profile link for handle
    const profileLink = postElement.querySelector('a[href*="/in/"]');
    const profileUrl = profileLink?.getAttribute("href") || "";
    const handleMatch = profileUrl.match(/\/in\/([^/?]+)/);
    const authorHandle = handleMatch ? handleMatch[1] : null;

    // Get post URL
    const postUrl = window.location.href;

    console.log("Rex: Extracted LinkedIn data", { content: content.substring(0, 50), authorName, authorHandle });

    return {
      platform: "linkedin",
      original_url: postUrl,
      content,
      author_name: authorName,
      author_handle: authorHandle,
      thread_id: null,
    };
  } catch (error) {
    console.error("Rex: Error extracting LinkedIn post data:", error);
    return null;
  }
}

// Create save button
function createSaveButton(): HTMLButtonElement {
  const button = document.createElement("button");
  button.className = "rex-save-btn rex-linkedin-btn";
  button.innerHTML = `
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="margin-right: 4px;">
      <path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path>
    </svg>
    Save to Rex
  `;
  button.title = "Save to Rex";
  button.style.cssText = `
    display: inline-flex;
    align-items: center;
    padding: 8px 12px;
    margin-left: 8px;
    background: transparent;
    border: 1px solid rgba(0,0,0,0.2);
    border-radius: 16px;
    cursor: pointer;
    color: rgba(0,0,0,0.6);
    font-size: 14px;
    font-weight: 600;
    font-family: -apple-system, system-ui, sans-serif;
    transition: all 0.2s ease;
  `;
  return button;
}

// Add save button to post
function addSaveButtonToPost(postElement: Element): void {
  // Check if button already exists
  if (postElement.querySelector(".rex-save-btn")) {
    return;
  }

  // Find the social actions bar - try multiple selectors
  const actionSelectors = [
    '.social-actions',
    '.feed-shared-social-actions',
    '[class*="social-actions"]',
    '.feed-shared-social-action-bar',
  ];

  let actionsBar: Element | null = null;
  for (const selector of actionSelectors) {
    actionsBar = postElement.querySelector(selector);
    if (actionsBar) break;
  }

  if (!actionsBar) {
    console.log("Rex: Could not find actions bar in LinkedIn post");
    return;
  }

  const button = createSaveButton();

  button.addEventListener("mouseover", () => {
    button.style.background = "rgba(0, 119, 181, 0.1)";
    button.style.borderColor = "#0077b5";
    button.style.color = "#0077b5";
  });

  button.addEventListener("mouseout", () => {
    if (!button.classList.contains("rex-saved")) {
      button.style.background = "transparent";
      button.style.borderColor = "rgba(0,0,0,0.2)";
      button.style.color = "rgba(0,0,0,0.6)";
    }
  });

  button.addEventListener("click", async (e) => {
    e.preventDefault();
    e.stopPropagation();

    const data = extractPostData(postElement);
    if (!data) {
      showNotification("Could not extract post data", "error");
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
        button.style.background = "rgba(0, 119, 181, 0.1)";
        button.style.borderColor = "#0077b5";
        button.style.color = "#0077b5";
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

  actionsBar.appendChild(button);
  console.log("Rex: Added save button to LinkedIn post");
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
  `;
  document.body.appendChild(notification);

  setTimeout(() => {
    notification.remove();
  }, 3000);
}

// Initialize
function init(): void {
  console.log("Rex: Initializing LinkedIn content script");

  // Post selectors
  const postSelectors = [
    '.feed-shared-update-v2',
    '.occludable-update',
    '[data-urn*="activity"]',
  ];

  // Observe for new posts
  const observer = new MutationObserver((mutations) => {
    for (const mutation of mutations) {
      if (mutation.type === "childList") {
        mutation.addedNodes.forEach((node) => {
          if (node instanceof Element) {
            for (const selector of postSelectors) {
              const posts = node.querySelectorAll(selector);
              posts.forEach(addSaveButtonToPost);

              if (node.matches && node.matches(selector)) {
                addSaveButtonToPost(node);
              }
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

  // Add buttons to existing posts
  let totalPosts = 0;
  for (const selector of postSelectors) {
    const posts = document.querySelectorAll(selector);
    totalPosts += posts.length;
    posts.forEach(addSaveButtonToPost);
  }
  console.log(`Rex: Found ${totalPosts} existing LinkedIn posts`);
}

// Run when DOM is ready
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
