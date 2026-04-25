# 🤖 Screen Assistant - AI-Powered GUI Automation

An intelligent screen automation tool that uses Ollama vision models to understand your screen and help you accomplish tasks through guided or automated assistance.

## ✨ Features

### 🎯 Guided Assistance Mode
- AI analyzes your screen and suggests the next step
- Shows visual highlight where to click
- You maintain full control - click to proceed
- Perfect for learning or when you want oversight

### ⚡ Automated Assistance Mode
- AI executes actions automatically
- Three speed levels:
  - **🐢 Slow**: Emphasizes visibility, 3-second delays between actions
  - **⚖️ Medium**: Balanced approach, 1.5-second delays
  - **🚀 Fast**: Priority on completion, 0.5-second delays
- Real-time visual feedback showing what's being clicked

### 🔒 Security Features
- **Security Lock**: Requires manual confirmation for dangerous actions
- Detects potentially harmful operations (deletions, system commands, etc.)
- Emergency stop button to halt automation immediately
- All actions logged in real-time status display

## 📋 Prerequisites

### 1. Ollama with Vision Model
You need Ollama running with a vision-capable model:

```bash
# Install Ollama (if not already installed)
# Visit https://ollama.ai for installation instructions

# Pull a vision model (llama3.2-vision recommended)
ollama pull llama3.2-vision

# Start Ollama server (if not already running)
ollama serve
```

Verify Ollama is running:
```bash
curl http://localhost:11434/api/tags
```

### 2. Python 3.8+
Ensure you have Python 3.8 or higher installed:
```bash
python3 --version
```

## 🚀 Installation

### 1. Clone or Download
```bash
# Create a directory for the project
mkdir screen-assistant
cd screen-assistant

# Copy the screen_assistant.py and requirements.txt files here
```

### 2. Create Virtual Environment (Recommended)
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. System Permissions
On **macOS** and **Linux**, you may need to grant accessibility permissions:

**macOS:**
1. Go to System Preferences → Security & Privacy → Privacy → Accessibility
2. Add Terminal or your Python executable to the allowed apps

**Linux:**
- Usually works out of the box
- If issues occur, ensure X11 or Wayland permissions are set

**Windows:**
- No special permissions needed

## 🎮 Usage

### Starting the Application
```bash
python3 screen_assistant.py
```

### Basic Workflow

1. **Select Mode**
   - Choose "Guided Assistance" for manual control
   - Choose "Automated Assistance" for automatic execution

2. **Set Speed** (Automated Mode Only)
   - Adjust slider: Slow (visible) ← Medium → Fast (quick)

3. **Enter Goal**
   - Type what you want to accomplish
   - Examples:
     - "Open Chrome and navigate to GitHub"
     - "Create a new folder called 'Projects' on the desktop"
     - "Find and open the Calculator app"

4. **Configure Security**
   - Keep Security Lock ON for safety (recommended)
   - System will ask permission for dangerous actions

5. **Start**
   - Click "Start" button
   - Watch the AI analyze and execute/suggest steps
   - Monitor progress in the status display

6. **Stop** (if needed)
   - Click "Stop" button anytime to halt execution
   - Safe to stop at any point

### Example Goals

**Simple Tasks:**
- "Open Firefox browser"
- "Minimize all windows"
- "Open the file manager"

**Multi-Step Tasks:**
- "Create a text file called 'notes.txt' and type 'Hello World'"
- "Open terminal and run 'ls' command"
- "Search for 'python tutorial' in the browser"

**Complex Workflows:**
- "Open LibreOffice Writer, create a document with title 'My Report', and save it"
- "Download the latest version of VS Code from the official website"

## 🎯 How It Works

### Architecture

1. **Screen Capture**: Takes screenshot of current screen state
2. **AI Analysis**: Sends screenshot to Ollama vision model
3. **Decision Making**: AI determines next action needed
4. **Visual Feedback**: Shows highlight where action will occur
5. **Execution**: Performs click (automatically or on user confirmation)
6. **Loop**: Repeats until goal is achieved

### Guided Mode Flow
```
Screenshot → AI Analysis → Show Highlight → Wait for User Click → Update Screen → Repeat
```

### Automated Mode Flow
```
Screenshot → AI Analysis → Show Highlight → Auto-delay → Execute Click → Update Screen → Repeat
```

## 🔧 Configuration

### Changing the Ollama Model
Edit `screen_assistant.py` and modify the model parameter:

```python
def __init__(self, screenshot_b64: str, goal: str, history: List[dict], 
             model: str = "llama3.2-vision"):  # Change this
```

Available vision models:
- `llama3.2-vision` (recommended, best balance)
- `llava` (alternative option)
- Any other Ollama vision model you have installed

### Adjusting Speed Delays
Modify the `get_automation_delay()` method:

```python
def get_automation_delay(self) -> int:
    delays = {
        AutomationSpeed.SLOW: 3000,    # milliseconds
        AutomationSpeed.MEDIUM: 1500,
        AutomationSpeed.FAST: 500
    }
    return delays[self.speed]
```

### Customizing Security Keywords
Edit the `is_dangerous_click()` method to add/remove dangerous keywords:

```python
dangerous_keywords = [
    'delete', 'remove', 'format', 'erase', 'close window',
    'shutdown', 'restart', 'logout', 'terminate', 'kill',
    'uninstall', 'reset', 'clear all', 'rm -rf', 'sudo'
    # Add your own keywords here
]
```

## 🛡️ Safety & Best Practices

### Security Lock
- **Always keep Security Lock ON** when trying new goals
- Review each dangerous action before approving
- The system detects keywords but isn't perfect

### Testing
- Start with simple goals in Guided mode
- Test in a safe environment (VM or test account)
- Don't use on production systems without testing

### Limitations
- AI may misinterpret complex UIs
- OCR/text recognition depends on model quality
- Works best with standard UI elements
- May struggle with custom applications

### When to Use Manual Override
- Complex forms with sensitive data
- Financial transactions
- System-critical operations
- Unfamiliar applications

## 🐛 Troubleshooting

### "Cannot connect to Ollama"
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# If not, start Ollama
ollama serve
```

### "Missing required package" errors
```bash
# Reinstall dependencies
pip install --force-reinstall -r requirements.txt
```

### Clicks not working on macOS
1. Grant Accessibility permissions
2. Go to System Preferences → Security & Privacy → Privacy
3. Add Terminal/Python to Accessibility

### AI not understanding the screen
- Try a different Ollama model
- Ensure screen resolution isn't too high (AI sees compressed version)
- Simplify the goal description
- Check Ollama model is vision-capable

### Precise icon targeting (template refinement)
- Place icon template files in an `icon_templates/` folder beside `screen_assistant.py`
- Supported template formats: `.png`, `.jpg`, `.jpeg`, `.bmp`, `.webp`
- Name templates with meaningful keywords used in your goals (for example `chrome_icon.png`, `settings_gear.png`)
- The assistant now performs multi-scale OpenCV template matching around the AI-predicted point before clicking
- If template score is low, automated mode will switch to guided confirmation for safety

### Highlight not showing
- Check if overlay window is behind other windows
- Try minimizing other windows
- Restart the application

## 📊 Status Messages

| Icon | Meaning |
|------|---------|
| 🚀 | Starting assistance |
| 📸 | Capturing screenshot |
| 🤔 | AI analyzing screen |
| 💡 | Next step determined |
| 👆 | Waiting for user click (guided mode) |
| ⏱️ | Countdown to auto-click |
| 🖱️ | Executing click |
| 🛑 | Action blocked by security |
| ✅ | Goal achieved |
| ❌ | Error occurred |
| ⏹️ | Stopped by user |

## 🔮 Advanced Usage

### Custom Prompting
The AI receives this prompt structure:
```
Analyze this screenshot and provide the next step to achieve the goal.

Goal: {your_goal}

Respond in JSON format:
{
    "next_step": "Description of action",
    "click_x": X coordinate,
    "click_y": Y coordinate,
    "completed": true/false,
    "reasoning": "Why this step"
}
```

You can modify this in the `OllamaWorker.run()` method for different behaviors.

### Conversation History
The system maintains conversation history, allowing the AI to remember previous steps. This is stored in `self.conversation_history` and persists for the entire session.

### Multi-Monitor Support
Currently supports primary monitor. For multi-monitor:
1. Ensure target is on primary monitor
2. Or modify screen capture to target specific monitor

## 📝 Future Enhancements

Potential improvements:
- [ ] Keyboard input support
- [ ] Multi-monitor targeting
- [ ] Recording mode (save action sequences)
- [ ] Replay saved sequences
- [ ] Better coordinate validation
- [ ] OCR integration for text fields
- [ ] Cloud AI model support (OpenAI GPT-4V, Claude)
- [ ] Custom action templates
- [ ] Undo last action
- [ ] Pause/Resume functionality

## 🤝 Contributing

Feel free to extend and customize this tool! Some ideas:
- Add support for different AI providers
- Implement action recording/replay
- Add more sophisticated security checks
- Create templates for common tasks

## ⚠️ Disclaimer

This tool can control your computer automatically. Use responsibly:
- Test in safe environments first
- Keep security lock enabled
- Don't use for unauthorized access
- Not responsible for unintended actions
- Always supervise automated operations

## 📄 License

Free to use, modify, and distribute. No warranties provided.

## 🙋 Support

Common issues and solutions are in the Troubleshooting section above. For Ollama-specific issues, visit:
- Ollama Documentation: https://ollama.ai
- Ollama GitHub: https://github.com/ollama/ollama

---

**Happy Automating! 🎉**
