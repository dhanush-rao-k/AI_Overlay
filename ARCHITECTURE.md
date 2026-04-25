# 🏗️ Screen Assistant - Architecture & Design

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface Layer                      │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Overlay    │  │  Highlight   │  │   Security   │     │
│  │   Window     │  │   Window     │  │   Dialog     │     │
│  │  (PyQt6)     │  │  (PyQt6)     │  │  (PyQt6)     │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│                   Control & Logic Layer                      │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────┐  │
│  │         Main Controller (OverlayWindow)              │  │
│  │  - State management                                  │  │
│  │  - Mode selection (Guided/Automated)                 │  │
│  │  - Speed control                                      │  │
│  │  - Security lock                                      │  │
│  │  - Event handling                                     │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│                    Processing Layer                          │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Screen     │  │   Ollama     │  │  Execution   │     │
│  │   Capture    │→ │   Worker     │→ │   Engine     │     │
│  │  (PyAutoGUI) │  │  (QThread)   │  │ (PyAutoGUI)  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│                    External Services                         │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Ollama API (Local)                      │  │
│  │  http://localhost:11434/api/chat                     │  │
│  │  - Vision model (llama3.2-vision)                    │  │
│  │  - Screen analysis                                    │  │
│  │  - Action generation                                  │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## Component Details

### 1. User Interface Layer

#### OverlayWindow (Main Window)
**Purpose:** Primary control interface
**Technology:** PyQt6 QMainWindow
**Features:**
- Mode selection (radio buttons)
- Speed slider
- Goal input
- Security toggle
- Status display
- Start/Stop controls

**State Variables:**
```python
- mode: AssistanceMode (GUIDED | AUTOMATED)
- speed: AutomationSpeed (SLOW | MEDIUM | FAST)
- is_running: bool
- current_goal: str
- conversation_history: List[dict]
- security_lock: bool
- current_target: ClickTarget
```

#### HighlightWindow
**Purpose:** Visual feedback overlay
**Technology:** PyQt6 QWidget with transparency
**Features:**
- Full-screen transparent overlay
- Red crosshair targeting
- Label with action description
- Always on top

**Rendering:**
```python
1. Create transparent pixmap
2. Draw circle at target coordinates
3. Draw crosshair lines
4. Draw label with background
5. Display over entire screen
```

#### SecurityDialog
**Purpose:** Confirmation for dangerous actions
**Technology:** PyQt6 QDialog (modal)
**Triggers:**
- Keywords: delete, format, shutdown, etc.
- Only when security_lock = True

---

### 2. Control & Logic Layer

#### State Machine

```
┌─────────┐
│  IDLE   │
└────┬────┘
     │ User clicks Start
     ↓
┌─────────────┐
│ CAPTURING   │ (Taking screenshot)
└────┬────────┘
     │
     ↓
┌─────────────┐
│ ANALYZING   │ (Ollama processing)
└────┬────────┘
     │
     ↓
┌─────────────┐
│ WAITING     │ (Guided: user click, Auto: timer)
└────┬────────┘
     │
     ↓
┌─────────────┐
│ EXECUTING   │ (Performing click)
└────┬────────┘
     │
     ├─→ Goal complete? → IDLE
     └─→ Continue → CAPTURING
```

#### Event Flow

**Guided Mode:**
```
User clicks Start
  → capture_screenshot()
  → process_next_step()
    → OllamaWorker.start()
      → handle_ollama_response()
        → show_highlight()
        → [User clicks highlighted area]
          → execute_click()
            → process_next_step() [loop]
```

**Automated Mode:**
```
User clicks Start
  → capture_screenshot()
  → process_next_step()
    → OllamaWorker.start()
      → handle_ollama_response()
        → show_highlight()
        → QTimer (delay based on speed)
          → execute_click()
            → process_next_step() [loop]
```

---

### 3. Processing Layer

#### OllamaWorker (QThread)
**Purpose:** Asynchronous AI processing
**Why Threading:** Prevents UI freezing during AI inference

**Workflow:**
```python
1. Receive screenshot (base64) + goal + history
2. Build message payload:
   - System prompt with JSON schema
   - User message with goal
   - Image data
3. POST to Ollama API
4. Parse JSON response
5. Emit signal with parsed data
6. OR emit error signal on failure
```

**Signals:**
- `response_ready(dict)`: AI response parsed
- `error_occurred(str)`: Error message

**Response Schema:**
```json
{
  "next_step": "Click the File menu",
  "click_x": 150,
  "click_y": 80,
  "completed": false,
  "reasoning": "Need to access file operations"
}
```

#### Screen Capture
**Technology:** PyAutoGUI
**Process:**
```python
1. Hide overlay windows
2. Wait 200ms (ensure hidden)
3. pyautogui.screenshot()
4. Convert to PNG
5. Base64 encode
6. Show overlay windows
7. Return encoded image
```

#### Execution Engine
**Technology:** PyAutoGUI
**Safety Checks:**
```python
1. Verify coordinates within screen bounds
2. Check security lock
3. Check dangerous keywords
4. Show confirmation dialog if needed
5. Execute click at (x, y)
6. Wait for UI response
```

---

## Data Structures

### ClickTarget
```python
@dataclass
class ClickTarget:
    x: int              # X coordinate
    y: int              # Y coordinate
    description: str    # Action description
    confidence: float   # AI confidence (0-1)
```

### Conversation History
```python
[
    {
        "role": "user",
        "content": "prompt with goal",
        "images": ["base64_image"]
    },
    {
        "role": "assistant",
        "content": "{json_response}"
    },
    # ... continues
]
```

---

## API Integration

### Ollama API Endpoint
```
POST http://localhost:11434/api/chat
```

### Request Format
```json
{
  "model": "llama3.2-vision",
  "messages": [
    {
      "role": "user",
      "content": "Analyze this screenshot...",
      "images": ["base64_encoded_image"]
    }
  ],
  "stream": false,
  "format": "json"
}
```

### Response Format
```json
{
  "message": {
    "role": "assistant",
    "content": "{...json response...}"
  },
  "created_at": "timestamp",
  "done": true
}
```

---

## Security Design

### Multi-Layer Protection

**Layer 1: Keyword Detection**
```python
dangerous_keywords = [
    'delete', 'remove', 'format', 'erase',
    'shutdown', 'restart', 'logout',
    'rm -rf', 'sudo', etc.
]
```

**Layer 2: User Confirmation**
- Modal dialog blocks execution
- Clear description of action
- Yes/No choice
- Defaults to safe option

**Layer 3: Manual Override**
- Security lock toggle
- Visible state in UI
- Can be disabled for trusted tasks

**Layer 4: Emergency Stop**
- Stop button always accessible
- Terminates worker thread
- Cleans up state
- Safe to use at any time

---

## Performance Optimization

### Async Processing
- AI inference in separate thread
- UI remains responsive
- No blocking operations

### Screenshot Efficiency
- Single capture per iteration
- Base64 encoding only once
- Efficient image compression

### Memory Management
- Thread cleanup after each use
- Limited conversation history
- Garbage collection of pixmaps

---

## Error Handling Strategy

### Connection Errors
```python
try:
    response = requests.post(...)
except requests.exceptions.ConnectionError:
    emit("Ollama not available")
except requests.exceptions.Timeout:
    emit("Request timeout")
```

### Parsing Errors
```python
try:
    parsed = json.loads(content)
except json.JSONDecodeError:
    # Attempt regex extraction
    # If fails, emit error
```

### UI Errors
- Graceful degradation
- Error messages in status display
- Modal dialogs for critical errors
- Never crash on user input

---

## Extensibility Points

### 1. Additional AI Providers
```python
class OpenAIWorker(QThread):
    """Alternative AI backend"""
    # Similar interface to OllamaWorker
```

### 2. Custom Actions
```python
class ActionExecutor:
    def click(self, x, y): ...
    def type_text(self, text): ...  # Future
    def press_key(self, key): ...   # Future
    def drag(self, x1, y1, x2, y2): ... # Future
```

### 3. Action Recording
```python
class ActionRecorder:
    """Record and replay sequences"""
    def record_start(): ...
    def record_stop(): ...
    def replay(): ...
```

### 4. Template System
```python
class GoalTemplate:
    """Pre-defined workflows"""
    templates = {
        "open_browser": "Open {browser} and navigate to {url}",
        "create_document": "Open {app} and create file named {name}"
    }
```

---

## Configuration System

### Config File Structure
```ini
[ollama]
api_url = ...
model = ...

[automation]
delay_fast = ...
delay_medium = ...
delay_slow = ...

[security]
default_lock_state = ...
dangerous_keywords = ...

[ui]
position = ...
window_width = ...
```

### Loading Config
```python
import configparser

config = configparser.ConfigParser()
config.read('config.ini')

ollama_url = config.get('ollama', 'api_url')
```

---

## Testing Architecture

### Unit Tests
- Individual component testing
- Mock Ollama responses
- UI component isolation

### Integration Tests
- End-to-end workflows
- Real Ollama integration
- Multi-step scenarios

### UI Tests
- PyQt test framework
- Simulated user interactions
- Screenshot validation

---

## Deployment Considerations

### Dependencies
```
PyQt6        → UI framework
pyautogui    → Screen control
requests     → HTTP client
Pillow       → Image processing
```

### Platform Requirements
- **macOS**: Accessibility permissions
- **Linux**: X11 or Wayland
- **Windows**: No special requirements

### Resource Requirements
- RAM: 4GB minimum (for Ollama + app)
- CPU: Modern multi-core (for vision model)
- Disk: ~5GB (for model storage)

---

## Future Architecture Enhancements

### Planned
1. **Plugin System**
   - Custom actions
   - Third-party integrations
   
2. **Cloud Sync**
   - Save/load workflows
   - Share templates
   
3. **Multi-Agent**
   - Parallel task execution
   - Agent coordination
   
4. **Advanced Vision**
   - OCR integration
   - Object detection
   - UI element recognition

### Considerations
- **Scalability**: Support for longer sessions
- **Reliability**: Better error recovery
- **Usability**: Simplified configuration
- **Security**: Enhanced protection mechanisms

---

## Code Organization

```
screen_assistant.py
├── Imports
├── Enums (AssistanceMode, AutomationSpeed)
├── Data Classes (ClickTarget)
├── OllamaWorker (QThread)
├── SecurityDialog (QDialog)
├── OverlayWindow (QMainWindow)
│   ├── __init__
│   ├── init_ui
│   ├── setup_highlight_overlay
│   ├── Event handlers
│   ├── Screenshot capture
│   ├── AI processing
│   ├── Action execution
│   └── Security checks
└── main()
```

---

## Design Decisions & Rationale

### Why PyQt6?
- Cross-platform UI
- Rich widget set
- Powerful threading
- Transparent windows
- Always-on-top support

### Why QThread for AI?
- Non-blocking inference
- Responsive UI
- Signal/slot communication
- Clean separation

### Why Ollama?
- Local processing (privacy)
- No API costs
- Vision model support
- Easy installation
- Active development

### Why PyAutoGUI?
- Simple API
- Cross-platform
- Reliable screen control
- Good documentation

---

This architecture is designed for:
✅ Modularity
✅ Extensibility
✅ Maintainability
✅ Safety
✅ Performance
✅ User experience
