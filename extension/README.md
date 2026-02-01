# Rex Chrome Extension

Chrome extension for saving Twitter and LinkedIn content to Rex.

## Setup

1. Install dependencies:
```bash
npm install
```

2. Build the extension:
```bash
npm run build
```

3. Load in Chrome:
   - Open Chrome and go to `chrome://extensions/`
   - Enable "Developer mode" (top right toggle)
   - Click "Load unpacked"
   - Select the `extension` folder

## Development

Watch for changes:
```bash
npm run watch
```

## Project Structure

```
extension/
├── manifest.json        # Extension manifest (Manifest V3)
├── src/
│   ├── background/      # Service worker
│   ├── content/         # Content scripts for Twitter/LinkedIn
│   ├── config.ts        # Configuration
│   └── types.ts         # TypeScript types
├── popup/               # Extension popup UI
├── content/             # Static content (CSS)
└── icons/               # Extension icons
```

## Features

- Save tweets from Twitter/X
- Save posts from LinkedIn
- Authentication via popup
- Visual feedback when saving
