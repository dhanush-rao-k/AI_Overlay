# 🧪 Screen Assistant - Testing Checklist

## Pre-Launch Testing Checklist

### Environment Setup ✓
- [ ] Python 3.8+ installed
- [ ] Ollama installed and running
- [ ] Vision model downloaded (llama3.2-vision)
- [ ] Dependencies installed from requirements.txt
- [ ] Accessibility permissions granted (macOS/Linux)

### Basic Functionality ✓

#### Application Launch
- [ ] Application starts without errors
- [ ] Overlay window appears
- [ ] Window positioned correctly (top-right)
- [ ] All UI elements visible

#### Mode Selection
- [ ] Guided mode radio button selectable
- [ ] Automated mode radio button selectable
- [ ] Speed slider only visible in automated mode
- [ ] Speed slider has 3 positions (Slow, Medium, Fast)

#### UI Interactions
- [ ] Goal text box accepts input
- [ ] Security lock button toggles (ON/OFF)
- [ ] Start button enables when mode selected + goal entered
- [ ] Stop button enables when running
- [ ] Close button closes application

### Guided Mode Testing ✓

#### Simple Goals
- [ ] **Test 1: Single Application Launch**
  - Goal: "Open Calculator"
  - Expected: Highlights calculator icon → waits for click → verifies open
  - Result: ☐ Pass ☐ Fail
  - Notes: _______________

- [ ] **Test 2: File Manager Navigation**
  - Goal: "Open file manager"
  - Expected: Highlights file manager → waits for click → verifies open
  - Result: ☐ Pass ☐ Fail
  - Notes: _______________

#### Multi-Step Goals
- [ ] **Test 3: Create Folder**
  - Goal: "Create a folder called 'Test' on the desktop"
  - Expected: Right-click desktop → New Folder → Name it → confirms
  - Result: ☐ Pass ☐ Fail
  - Notes: _______________

- [ ] **Test 4: Open and Type**
  - Goal: "Open text editor and type 'Hello World'"
  - Expected: Opens editor → clicks in text area → types text
  - Result: ☐ Pass ☐ Fail
  - Notes: _______________

#### Edge Cases
- [ ] **Test 5: Application Not Found**
  - Goal: "Open NonExistentApp"
  - Expected: Should indicate completion=false or request clarification
  - Result: ☐ Pass ☐ Fail
  - Notes: _______________

- [ ] **Test 6: Ambiguous Goal**
  - Goal: "Open it"
  - Expected: Should request clarification
  - Result: ☐ Pass ☐ Fail
  - Notes: _______________

### Automated Mode Testing ✓

#### Speed Variations
- [ ] **Test 7: Slow Speed (3s delay)**
  - Goal: "Open Calculator"
  - Mode: Automated, Speed: Slow
  - Expected: Shows highlight for 3 seconds → auto-clicks
  - Result: ☐ Pass ☐ Fail
  - Actual delay: _____s

- [ ] **Test 8: Medium Speed (1.5s delay)**
  - Goal: "Open file manager"
  - Mode: Automated, Speed: Medium
  - Expected: Shows highlight for 1.5 seconds → auto-clicks
  - Result: ☐ Pass ☐ Fail
  - Actual delay: _____s

- [ ] **Test 9: Fast Speed (0.5s delay)**
  - Goal: "Minimize all windows"
  - Mode: Automated, Speed: Fast
  - Expected: Shows highlight for 0.5 seconds → auto-clicks
  - Result: ☐ Pass ☐ Fail
  - Actual delay: _____s

#### Complex Workflows
- [ ] **Test 10: Multi-Step Automation**
  - Goal: "Open Firefox and navigate to google.com"
  - Mode: Automated, Speed: Medium
  - Expected: Opens browser → types URL → presses enter
  - Result: ☐ Pass ☐ Fail
  - Steps completed: _____

### Security Lock Testing ✓

#### With Lock ON
- [ ] **Test 11: Delete Action (Blocked)**
  - Goal: "Delete the Test folder"
  - Security: ON
  - Expected: Shows security dialog → requires confirmation
  - Result: ☐ Pass ☐ Fail
  - Dialog appeared: ☐ Yes ☐ No

- [ ] **Test 12: System Command (Blocked)**
  - Goal: "Open terminal and run rm command"
  - Security: ON
  - Expected: Shows security dialog → requires confirmation
  - Result: ☐ Pass ☐ Fail
  - Dialog appeared: ☐ Yes ☐ No

- [ ] **Test 13: Safe Action (Not Blocked)**
  - Goal: "Open Calculator"
  - Security: ON
  - Expected: Executes without security dialog
  - Result: ☐ Pass ☐ Fail
  - Dialog appeared: ☐ Yes ☐ No

#### With Lock OFF
- [ ] **Test 14: Delete Action (Unblocked)**
  - Goal: "Delete the Test folder"
  - Security: OFF
  - Expected: Executes without confirmation
  - Result: ☐ Pass ☐ Fail
  - Warning: Use test data only!

### Stop Functionality ✓

- [ ] **Test 15: Stop During Analysis**
  - Start automation → Click Stop during AI analysis
  - Expected: Stops cleanly, returns to ready state
  - Result: ☐ Pass ☐ Fail

- [ ] **Test 16: Stop During Delay**
  - Start automated mode → Click Stop during countdown
  - Expected: Cancels click, stops cleanly
  - Result: ☐ Pass ☐ Fail

- [ ] **Test 17: Stop After Click**
  - Start automation → Let one click execute → Click Stop
  - Expected: Stops after current step
  - Result: ☐ Pass ☐ Fail

### Visual Feedback ✓

- [ ] **Test 18: Highlight Visibility**
  - Verify highlight appears on correct location
  - Check circle size, color, lines visible
  - Label text readable
  - Result: ☐ Pass ☐ Fail

- [ ] **Test 19: Overlay Positioning**
  - Verify overlay stays on top
  - Check doesn't interfere with clicks (in automated)
  - Verify transparency where expected
  - Result: ☐ Pass ☐ Fail

### Status Display ✓

- [ ] **Test 20: Status Messages**
  - Verify messages appear with timestamps
  - Check auto-scroll to latest message
  - Verify emoji icons display correctly
  - Result: ☐ Pass ☐ Fail

- [ ] **Test 21: Error Messages**
  - Trigger an error (disconnect Ollama during use)
  - Verify error shows in status
  - Check error dialog appears
  - Result: ☐ Pass ☐ Fail

### Ollama Integration ✓

- [ ] **Test 22: Screenshot Capture**
  - Verify screenshot captures correct screen
  - Check overlay hidden during capture
  - Verify image quality acceptable
  - Result: ☐ Pass ☐ Fail

- [ ] **Test 23: AI Response Parsing**
  - Verify JSON response parsed correctly
  - Check all fields extracted (next_step, click_x, click_y, etc.)
  - Verify handles malformed JSON gracefully
  - Result: ☐ Pass ☐ Fail

- [ ] **Test 24: Conversation History**
  - Start multi-step task
  - Verify AI remembers previous steps
  - Check doesn't repeat completed actions
  - Result: ☐ Pass ☐ Fail

### Error Handling ✓

- [ ] **Test 25: Ollama Disconnected**
  - Stop Ollama service mid-task
  - Expected: Error message, clean stop
  - Result: ☐ Pass ☐ Fail

- [ ] **Test 26: Invalid Coordinates**
  - If AI returns coordinates outside screen bounds
  - Expected: Handled gracefully or clamped
  - Result: ☐ Pass ☐ Fail

- [ ] **Test 27: Network Issues**
  - Block localhost:11434
  - Expected: Clear error message on start
  - Result: ☐ Pass ☐ Fail

### Performance ✓

- [ ] **Test 28: Response Time**
  - Average time from screenshot to AI response: _____s
  - Acceptable: < 10s for llama3.2-vision
  - Result: ☐ Pass ☐ Fail

- [ ] **Test 29: Memory Usage**
  - Monitor memory during extended use
  - Check for memory leaks
  - Result: ☐ Pass ☐ Fail

- [ ] **Test 30: CPU Usage**
  - Monitor CPU during automation
  - Verify doesn't freeze system
  - Result: ☐ Pass ☐ Fail

---

## Platform-Specific Testing

### macOS ✓
- [ ] Accessibility permissions prompt appears
- [ ] Permissions work when granted
- [ ] pyautogui clicks work correctly
- [ ] Overlay stays on top of all windows
- [ ] Security Lock dialog renders properly

### Linux ✓
- [ ] X11/Wayland compatibility
- [ ] Screenshot capture works
- [ ] pyautogui works without sudo
- [ ] Window management correct
- [ ] All fonts render properly

### Windows ✓
- [ ] No admin required for basic use
- [ ] Screenshots capture correctly
- [ ] pyautogui mouse control works
- [ ] Overlay positioning correct
- [ ] UAC prompts handled

---

## Regression Testing (After Changes)

Run these tests after any code modifications:

### Critical Path
1. [ ] Start application
2. [ ] Select mode
3. [ ] Enter goal
4. [ ] Execute one complete task
5. [ ] Stop successfully
6. [ ] Close application

### Security Critical
1. [ ] Security lock enables by default
2. [ ] Dangerous keywords trigger dialog
3. [ ] Dialog has Yes/No options
4. [ ] "No" stops automation
5. [ ] "Yes" allows action

---

## User Acceptance Testing Scenarios

### Scenario 1: New User First Time
1. User installs Ollama
2. User runs install script
3. User launches application
4. User selects Guided mode
5. User enters "Open Calculator"
6. User clicks Start
7. User follows highlight and clicks
8. Calculator opens successfully

**Success Criteria:**
- [ ] No errors encountered
- [ ] Clear what to do at each step
- [ ] Calculator opened as expected

### Scenario 2: Power User Automation
1. User familiar with interface
2. Sets Automated mode, Fast speed
3. Security Lock OFF
4. Goal: "Create 5 new folders named Folder1 to Folder5"
5. Clicks Start
6. Watches automation complete

**Success Criteria:**
- [ ] All 5 folders created
- [ ] Correct naming
- [ ] No intervention needed

### Scenario 3: Security Conscious User
1. User wants high security
2. Keeps Security Lock ON
3. Goal: "Delete all test files"
4. Security dialog appears for each delete
5. User can approve or deny each

**Success Criteria:**
- [ ] Dialog appears for dangerous actions
- [ ] User has control
- [ ] Can stop at any point

---

## Bug Report Template

```
Bug ID: ____
Date: ____
Tester: ____

Title: [Short description]

Steps to Reproduce:
1. 
2. 
3. 

Expected Behavior:


Actual Behavior:


System Info:
- OS: 
- Python Version: 
- Ollama Version: 
- Model Used: 

Severity: [ ] Critical [ ] High [ ] Medium [ ] Low

Screenshots: [Attach if applicable]

Additional Notes:

```

---

## Test Completion Summary

Total Tests: 30
Tests Passed: ☐ ___
Tests Failed: ☐ ___
Tests Skipped: ☐ ___

Pass Rate: ___%

Critical Bugs Found: ___
High Priority Bugs: ___
Medium Priority Bugs: ___
Low Priority Bugs: ___

**Ready for Release:** ☐ Yes ☐ No

**Tester Signature:** _______________
**Date:** _______________

---

## Continuous Testing Checklist

Run these periodically:

### Weekly
- [ ] Test with latest Ollama version
- [ ] Verify dependencies up to date
- [ ] Check for security vulnerabilities
- [ ] Test on latest OS updates

### Monthly
- [ ] Full regression test suite
- [ ] Performance benchmarking
- [ ] User feedback review
- [ ] Update documentation

### Before Each Release
- [ ] All tests passing
- [ ] No critical bugs open
- [ ] Documentation updated
- [ ] README accurate
- [ ] Config file validated
