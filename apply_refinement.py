#!/usr/bin/env python3
"""Apply confidence-based refinement changes to screen_assistant.py"""

import re

# Read file
with open('screen_assistant.py', 'r') as f:
    content = f.read()

# Change 1: Add zoomed_refinement_attempted state variable
old_state = '        self.auto_execute_confidence_threshold = 0.72\n        self.retry_streak_by_action'
new_state = '        self.auto_execute_confidence_threshold = 0.72\n        self.zoomed_refinement_attempted = False  # Track if we\'ve already tried zoomed re-analysis for current click\n        self.retry_streak_by_action'
if old_state in content:
    content = content.replace(old_state, new_state)
    print("✓ Added zoomed_refinement_attempted state variable")
else:
    print("✗ Failed to find state variable location")

# Change 2: Add crop_and_encode_region method
crop_method = '''
    def crop_and_encode_region(self, center_x: float, center_y: float, zoom_factor: float = 2.0) -> str:
        """Capture a zoomed-in region around a point and return base64 encoded image."""
        self.hide()
        self.highlight_window.hide()
        QApplication.processEvents()
        time.sleep(0.2)
        
        # Capture full screen
        full_screenshot = ImageGrab.grab(all_screens=True)
        scale = QApplication.primaryScreen().devicePixelRatio()
        logical_w = int(full_screenshot.width / scale)
        logical_h = int(full_screenshot.height / scale)
        full_screenshot = full_screenshot.resize((logical_w, logical_h), Image.LANCZOS)
        
        # Calculate crop region (zoom around center point)
        crop_w = int(full_screenshot.width / zoom_factor)
        crop_h = int(full_screenshot.height / zoom_factor)
        left = max(0, int(center_x - crop_w / 2))
        top = max(0, int(center_y - crop_h / 2))
        right = min(full_screenshot.width, left + crop_w)
        bottom = min(full_screenshot.height, top + crop_h)
        
        # Crop and encode
        cropped = full_screenshot.crop((left, top, right, bottom))
        buffer = BytesIO()
        cropped.save(buffer, format='PNG')
        self.show()
        return base64.b64encode(buffer.getvalue()).decode('utf-8')'''

pointer_method_end = '        return float(pos.x), float(pos.y)\n    \n    def on_mode_changed'
if pointer_method_end in content:
    content = content.replace(pointer_method_end, '        return float(pos.x), float(pos.y)' + crop_method + '\n    def on_mode_changed')
    print("✓ Added crop_and_encode_region method")
else:
    print("✗ Failed to find pointer method location")

# Change 3: Add low-confidence refinement logic in handle_ollama_response
refinement_logic = '''
            # Confidence-based refinement: if confidence is low and we haven't tried zoomed re-analysis yet, try zoomed crop
            if confidence < 0.6 and not self.zoomed_refinement_attempted:
                self.zoomed_refinement_attempted = True
                self.add_status(
                    f"🔍 Low confidence ({confidence:.2f}): requesting zoomed re-analysis..."
                )
                zoomed_b64 = self.crop_and_encode_region(float(click_point[0]), float(click_point[1]), zoom_factor=2.5)
                
                # Build new request with zoomed image
                self.conversation_history.append({
                    "role": "user",
                    "content": (
                        "I need a more precise click location. Here is a zoomed-in view of the target region. "
                        "Analyze this zoomed screenshot and provide exact click coordinates within this zoomed image. "
                        "Use the same response format with click_x and click_y in image_pixels space (0,0 at top-left of this zoomed image)."
                    ),
                    "images": [zoomed_b64],
                })
                
                # Re-analyze with zoomed context
                QTimer.singleShot(500, self.process_next_step)
                return
            
            self.zoomed_refinement_attempted = False  # Reset for next action'''

old_click_logic = '''            self.no_click_streak = 0
            self.click_confirms_completion = False
            self.reset_retry_for_action("click")
            self.current_target = ClickTarget(
                x=click_point[0],
                y=click_point[1],
                description=next_step,
                confidence=confidence,
            )

            if self.mode == AssistanceMode.AUTOMATED and confidence < self.auto_execute_confidence_threshold:'''

new_click_logic = '''            self.no_click_streak = 0
            self.click_confirms_completion = False
            self.reset_retry_for_action("click")
            self.current_target = ClickTarget(
                x=click_point[0],
                y=click_point[1],
                description=next_step,
                confidence=confidence,
            )

''' + refinement_logic + '''

            if self.mode == AssistanceMode.AUTOMATED and confidence < self.auto_execute_confidence_threshold:'''

if old_click_logic in content:
    content = content.replace(old_click_logic, new_click_logic)
    print("✓ Added confidence-based refinement logic")
else:
    print("✗ Failed to find click logic location")

# Write back
with open('screen_assistant.py', 'w') as f:
    f.write(content)
print("✓ File updated successfully")
