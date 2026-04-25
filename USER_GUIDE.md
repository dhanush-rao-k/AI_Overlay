# 📚 Screen Assistant - User Guide

## Quick Start Guide

### First Time Setup (5 minutes)

1. **Install Ollama**
   ```bash
   # Visit https://ollama.ai and follow installation for your OS
   ```

2. **Pull Vision Model**
   ```bash
   ollama pull llama3.2-vision
   ```

3. **Run Ollama**
   ```bash
   ollama serve
   ```
   Keep this terminal open!

4. **Install Screen Assistant**
   ```bash
   ./install.sh
   ```

5. **Run Screen Assistant**
   ```bash
   ./run.sh
   ```

---

## Understanding the Interface

### Main Window Components

```
┌─────────────────────────────────┐
│   🤖 Screen Assistant           │
├─────────────────────────────────┤
│ Select Mode:                    │
│ ○ 🎯 Guided Assistance          │
│ ○ ⚡ Automated Assistance        │
│                                 │
│ Automation Speed:               │
│ [🐢────⚖️────🚀]                │
│                                 │
│ Goal:                           │
│ ┌─────────────────────────────┐ │
│ │ Enter your goal here...     │ │
│ └─────────────────────────────┘ │
│                                 │
│ [🔒 Security Lock: ON]          │
│                                 │
│ [▶️ Start]  [⏹️ Stop]           │
│                                 │
│ Status:                         │
│ ┌─────────────────────────────┐ │
│ │ [12:30:45] Ready...         │ │
│ └─────────────────────────────┘ │
│                                 │
│ [✕ Close]                       │
└─────────────────────────────────┘
```

---

## Mode Selection

### 🎯 Guided Assistance
**When to use:**
- Learning new software
- Performing sensitive operations
- Want to verify each step
- Training purposes

**How it works:**
1. AI analyzes screen
2. Shows where to click (red crosshair)
3. Waits for you to click
4. Moves to next step

**Example scenario:**
"Installing a new application where you want to see each step"

---

### ⚡ Automated Assistance
**When to use:**
- Repetitive tasks
- Well-defined workflows
- Testing automation
- Time-saving operations

**How it works:**
1. AI analyzes screen
2. Shows where it will click
3. Automatically clicks after delay
4. Continues to next step

**Example scenario:**
"Opening multiple applications in sequence"

---

## Speed Settings (Automated Mode)

### 🐢 Slow (3 seconds)
- **Best for:** Watching what's happening
- **Use case:** Learning, debugging, demonstrations
- **Delay:** 3 seconds between actions
- **Visibility:** Maximum - you see everything clearly

### ⚖️ Medium (1.5 seconds)
- **Best for:** Normal automation
- **Use case:** Standard workflows, balanced approach
- **Delay:** 1.5 seconds between actions
- **Visibility:** Good - enough time to follow along

### 🚀 Fast (0.5 seconds)
- **Best for:** Quick task completion
- **Use case:** Simple repetitive tasks, speed priority
- **Delay:** 0.5 seconds between actions
- **Visibility:** Minimal - executes rapidly

---

## Writing Effective Goals

### ✅ Good Goals (Clear, Specific)

```
✓ "Open Firefox browser"
  → Simple, single action, clear target

✓ "Create a new folder called 'Work' on the desktop"
  → Specific name and location

✓ "Open Calculator and compute 15 * 23"
  → Clear sequence with specific values

✓ "Search for 'Python tutorials' in Google Chrome"
  → Application specified, search term clear

✓ "Open LibreOffice Writer and type 'Meeting Notes'"
  → Application and content specified
```

### ❌ Avoid These (Vague, Ambiguous)

```
✗ "Do something with files"
  → What action? Which files?

✗ "Open it"
  → Open what?

✗ "Make it better"
  → Subjective, unclear action

✗ "Fix my computer"
  → Too broad, undefined problem

✗ "Help me"
  → No specific goal
```

---

## Example Workflows

### Beginner Examples (Start Here!)

#### 1. Open an Application
```
Mode: Guided
Goal: "Open the Calculator application"
Expected: AI finds and clicks calculator icon
```

#### 2. Create a File
```
Mode: Guided
Goal: "Open text editor and create a file called test.txt"
Expected: Opens editor, creates new file, saves with name
```

#### 3. Search the Web
```
Mode: Guided
Goal: "Open Firefox and search for 'weather today'"
Expected: Opens browser, types in search, submits
```

### Intermediate Examples

#### 4. Multi-Step Task
```
Mode: Automated (Medium speed)
Goal: "Create a folder named 'Projects' on desktop and open it"
Expected: Right-clicks desktop → New Folder → Names it → Opens it
```

#### 5. Application Workflow
```
Mode: Automated (Slow speed)
Goal: "Open LibreOffice Writer, type 'Hello World', and save as hello.odt"
Expected: Opens app → Types text → Save dialog → Names file → Saves
```

#### 6. File Management
```
Mode: Guided
Goal: "Find the Downloads folder and create a new subfolder called 'Images'"
Expected: Opens file manager → Navigates to Downloads → Creates folder
```

### Advanced Examples

#### 7. Complex Navigation
```
Mode: Automated (Medium speed)
Goal: "Open system settings, go to display settings, and check current resolution"
Expected: Opens settings → Finds display → Shows resolution info
```

#### 8. Web Automation
```
Mode: Automated (Slow speed)
Goal: "Open GitHub, search for 'python projects', and view the first result"
Expected: Opens browser → Goes to GitHub → Searches → Clicks first result
```

---

## Security Lock Feature

### 🔒 Security Lock ON (Recommended)

**Protected Actions:**
- Deletions (`delete`, `remove`, `erase`)
- System commands (`shutdown`, `restart`, `logout`)
- Terminal commands (`rm -rf`, `sudo`)
- Application closures (`close window`, `terminate`)
- Dangerous operations (`format`, `reset`, `uninstall`)

**What Happens:**
1. AI identifies potentially dangerous action
2. Shows security dialog
3. You approve or deny
4. If denied, automation stops

**Example:**
```
Goal: "Delete all files in Downloads"
→ Security dialog appears
→ "The system wants to perform: Delete all files"
→ You must click Yes or No
```

### 🔓 Security Lock OFF (Use Carefully!)

**When to disable:**
- You fully trust the goal
- Testing in safe environment
- Performing known-safe operations

**Warnings:**
- No confirmation dialogs
- Actions execute immediately
- Higher risk of mistakes

---

## Understanding the Status Display

### Status Message Examples

```
[12:30:45] 🚀 Starting Guided mode...
  → Assistant is initializing

[12:30:46] Goal: Open Calculator
  → Your goal has been set

[12:30:47] 📸 Capturing screen state...
  → Taking screenshot for AI analysis

[12:30:48] 🤔 Analyzing with AI...
  → Sending to Ollama model

[12:30:50] 💡 Next step: Click the application menu
  → AI has determined the next action

[12:30:50]    Reasoning: Need to access applications to find Calculator
  → AI's explanation (helps you understand)

[12:30:50] 👆 Click the highlighted area to proceed
  → In Guided mode - waiting for you

[12:30:52] 🖱️ Clicking at (120, 450)
  → Executing the click action

[12:30:55] ✅ Goal achieved!
  → Task completed successfully
```

---

## Visual Feedback

### Highlight Indicator

When AI identifies where to click, you'll see:

```
        │
────────┼────────  ← Crosshair lines
        │
        ●          ← Center point (click location)
        │
   ┌────────────┐
   │ Click here │  ← Description label
   └────────────┘
```

**Colors:**
- Red circle: Click target
- Black background: Label
- White text: Description

---

## Troubleshooting Common Issues

### Issue: "Cannot connect to Ollama"

**Solution:**
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# If not running, start it
ollama serve
```

---

### Issue: Clicks Not Happening

**Possible causes:**
1. Accessibility permissions not granted
2. Security lock blocking action
3. AI couldn't identify click location

**Solutions:**
- macOS: Grant accessibility permissions in System Preferences
- Check status display for security warnings
- Try more specific goal description
- Use Guided mode to verify AI understanding

---

### Issue: AI Not Understanding Screen

**Solutions:**
1. **Simplify the goal**
   - Before: "Do the thing with the menu"
   - After: "Click the File menu"

2. **Be more specific**
   - Before: "Open browser"
   - After: "Open Firefox browser"

3. **Break into steps**
   - Instead of: "Set up email account"
   - Try: "Open email client" → then → "Click add account"

4. **Check screen resolution**
   - Very high resolution may be compressed
   - Try on normal/lower resolution display

---

### Issue: Highlight Not Visible

**Solutions:**
- Minimize other fullscreen apps
- Check if overlay is behind windows
- Restart the application
- Try different window manager settings

---

## Best Practices

### DO ✅

1. **Start with Guided Mode**
   - Get familiar with how AI interprets goals
   - Verify actions before automating

2. **Use Security Lock**
   - Especially for new goals
   - Protect against mistakes

3. **Test in Safe Environment**
   - Use test folders/files
   - Try on non-production systems first

4. **Write Clear Goals**
   - Specific applications
   - Exact file/folder names
   - Clear actions

5. **Monitor Status Display**
   - Watch AI's reasoning
   - Catch issues early

### DON'T ❌

1. **Don't Use for Financial Transactions**
   - Too risky
   - Manual control better

2. **Don't Disable Security Blindly**
   - Only for trusted, tested goals

3. **Don't Ignore Warnings**
   - Security dialogs are there for a reason

4. **Don't Use on Unfamiliar Systems**
   - Test locally first

5. **Don't Leave Unattended**
   - Always supervise automated mode
   - Keep Stop button accessible

---

## Emergency Procedures

### How to Stop Immediately

1. **Click Stop Button**
   - Cleanest way to halt

2. **Close Overlay Window**
   - Emergency stop if button not responding

3. **Kill Process**
   ```bash
   # If application freezes
   pkill -f screen_assistant.py
   ```

4. **Move Mouse Rapidly**
   - Can interrupt automated clicking
   - Gives you time to hit Stop

---

## Performance Tips

### Making AI Respond Faster

1. **Use Faster Model**
   - Try different Ollama models
   - Some process faster than others

2. **Lower Screen Resolution**
   - Smaller images process quicker
   - Less detail but faster response

3. **Close Unnecessary Windows**
   - Simpler screens = easier analysis
   - AI focuses better

### Making Automation Smoother

1. **Adjust Speed Settings**
   - Fast mode for simple tasks
   - Slow mode for complex UIs

2. **Simplify Desktop**
   - Less clutter = better accuracy
   - Clear visual targets

3. **Use Standard Themes**
   - Default OS appearance
   - AI trained on common UIs

---

## Privacy & Data

### What Data is Sent?

- **Screenshots**: Sent to local Ollama instance
- **Goals**: Used in AI prompts
- **No cloud upload**: Everything stays on your machine

### Ollama Privacy

- Runs locally on your computer
- No data sent to external servers
- Models downloaded once, used offline

### Security Considerations

- Screenshots may contain sensitive info
- Only capture what's necessary
- Be mindful of passwords, personal data on screen

---

## Keyboard Shortcuts (Future)

*Coming in future versions:*
- `Ctrl+S` - Quick stop
- `Ctrl+P` - Pause/Resume
- `Ctrl+R` - Reset goal
- `Escape` - Hide overlay

---

## Getting Help

### Common Questions

**Q: How do I know if it's working?**
A: Check the status display - it shows each step

**Q: Can I pause automation?**
A: Currently use Stop button - pause coming in future

**Q: What if AI makes a mistake?**
A: Use Stop button immediately, then Undo in the application

**Q: Can I customize the AI prompts?**
A: Yes, edit the prompt in `screen_assistant.py` → `OllamaWorker.run()`

**Q: Does it work on all applications?**
A: Works best on standard UI elements, may struggle with custom apps

---

## Next Steps

Now that you understand the basics:

1. **Try the Beginner Examples**
   - Get comfortable with the interface
   - Learn how AI interprets goals

2. **Experiment with Modes**
   - Compare Guided vs Automated
   - Test different speeds

3. **Create Your Own Workflows**
   - Start with simple tasks
   - Build up to complex sequences

4. **Customize Settings**
   - Adjust delays
   - Modify security keywords
   - Try different AI models

Happy Automating! 🚀
