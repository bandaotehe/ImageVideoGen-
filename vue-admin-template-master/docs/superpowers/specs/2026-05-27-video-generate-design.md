# Video Generate Page Design

## Overview

AI video generation page. User provides a reference video and text input (script/description/idea), sets target duration, and the system generates a video matching the reference video's style, composition, elements and content.

---

## Layout & Routing

- **Route:** `/video-generate`
- **Layout:** Full-screen (`hideLayoutSidebar: true`), same as chat page
- **File:** `src/views/video-generate/index.vue`
- **Sidebar nav entry:** meta title = "视频生成", icon = `el-icon-video-camera`

---

## Component Tree

```
VideoGenerate (index.vue)
├── VideoInputPanel      — left fixed panel (380px), scrollable
│   ├── ReferenceVideo   — upload + URL input, thumbnail preview
│   ├── ScriptInput      — textarea for script/description
│   ├── DurationSelector — slider + numeric input, linked
│   └── ModeToggle       — auto/manual toggle + action buttons
└── VideoOutputArea      — right waterfall display area
    └── OutputCard       — reusable stage card (repeated per stage)
```

State managed locally via component `data`, no Vuex module. Only this page needs the state.

---

## Left Panel Components

### ReferenceVideo

- Upload button via `el-upload` (accepts mp4/mov, single file, max 200MB)
- URL input (`el-input` + confirm button, paste video URL)
- After upload/input: show video thumbnail (captured first frame or cover), hover to preview playback
- Small × button to remove selected video
- Uploaded video retained for 24h server-side for reuse

### ScriptInput

- `el-input` type="textarea", 4-5 rows
- Placeholder: "输入视频脚本、画面描述或任何创意想法..."
- Optional character count below

### DurationSelector

- `el-slider` range 5-120 seconds, step 5, default 30
- `el-input-number` next to slider for precise input
- Bidirectional binding between slider and input

### ModeToggle

- Two-button toggle: `一键生成` | `手动推进`
- **Auto mode:** Single large primary "开始生成" button (full width)
- **Manual mode:** Sequential action buttons:
  1. 分析参考视频
  2. 生成脚本
  3. 生成首帧
  4. 拆分分镜
  5. 渲染视频
  - Current step highlighted, completed steps grayed/disabled
  - Only one step active at a time

---

## Right Waterfall Display

### OutputCard Structure

```
┌──────────────────────────────────────────┐
│ icon  Stage Name              time/status │  ← collapsible header
├──────────────────────────────────────────┤
│ Content area (type-dependent):            │
│ · Text: prompt/script + edit button       │
│ · Image: first frame preview, click zoom  │
│ · Video: shot clip / full video player    │
│ · Shot list: grid of sub-cards, each has  │
│   thumbnail + prompt + index              │
├──────────────────────────────────────────┤
│ Action bar (manual mode): [Edit] [Regen]  │  ← manual mode only
└──────────────────────────────────────────┘
```

### Stage Card Order

| # | Stage | Content |
|---|-------|---------|
| 1 | 视频分析 | Reference video analysis: camera language, color tone, composition, rhythm |
| 2 | 生成脚本 | Full video script text, editable in manual mode |
| 3 | 首帧预览 | Generated first frame image, click to enlarge |
| 4 | 分镜列表 | Each shot thumbnail + prompt, displayed in 2-column grid |
| 5 | 完整视频 | Video player with download button |

### Interactions

- **Auto mode:** Cards appear 1→5 sequentially with slide-in animation. In-progress cards show loading spinner.
- **Manual mode:** User clicks step → card appears with loading → content renders on completion.
- All text content is editable in manual mode (prompts, scripts). Edit triggers re-generation of that stage.
- Cards expand by default, collapsible via header click.
- Scroll auto-scrolls to newest card when it appears.

---

## API Design (Frontend)

New file: `src/api/videoGenerate.js`

| Function | Method | Endpoint | Purpose |
|----------|--------|----------|---------|
| `uploadVideo(file)` | POST | `/uploadVideo` | Upload reference video |
| `analyzeVideo(sessionId)` | POST | `/video/analyze` | Analyze reference video features |
| `generateScript(data)` | POST | `/video/script` | Generate script from analysis + user text |
| `previewFrame(data)` | POST | `/video/preview-frame` | Generate first frame preview |
| `splitShots(data)` | POST | `/video/split-shots` | Split script into shots with prompts |
| `renderVideo(data)` | POST | `/video/render` | Render full video from all shots |
| `getTaskStatus(taskId)` | GET | `/video/status/{taskId}` | Poll task status |

All generation endpoints are async (return taskId, poll for result).

---

## States & Edge Cases

### Loading states
- Each OutputCard has its own loading spinner during generation
- The mode action button shows loading + is disabled during active generation
- Streaming/progress indicator during video render (elapsed time)

### Empty states
- No reference video selected: card area shows placeholder "上传参考视频开始创作"
- No results yet: empty waterfall with illustration

### Error states
- Upload failure: toast error, allow retry
- Generation failure per stage: card shows error message + retry button
- Network timeout: show reconnect prompt

### Edge cases
- User switches mode mid-generation: warn via `this.$confirm` that current progress will be lost
- Page refresh: persist current session ID to localStorage so user can resume
- Multiple rapid clicks on manual step: disable button after click until result returns
- Very long script (>5000 chars): warn user that generation quality may degrade

---

## Theme

Follows the same CSS custom properties (Design Token) pattern as the chat page. Uses `data-theme` attribute on root for light/dark mode toggle. A small theme toggle button in the top-right corner.
