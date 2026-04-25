#!/usr/bin/env python3
"""Apply confidence-based refinement to screen_assistant.py"""
import re

with open('screen_assistant.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Change 1: Add zoomed_refinement_attempted after auto_execute_confidence_threshold
new_lines = []
for i, line in enumerate(lines):
    new_lines.append(line)
    if 'self.auto_execute_confidence_threshold = 0.72' in line:
        new_lines.append('        self.zoomed_refinement_attempted = False  # Track zoomed re-analysis attempts\n')
        print("✓ Added zoomed_refinement_attempted state")

lines = new_lines

# Change 2: Add crop_and_encode_region method after get_pointer_position_logical
crop_method = '''
    def crop_and_encode_region(self, center_x: float, center_y: float, zoom_factor: float = 2.0) -> str:
        """Capture zoomed-in region around a point and return base64 encoded image."""
        self.hide()
        self.highlight_window.hide()
        QApplication.processEvents()
        time.sleep(0.2)
        
        full_screenshot = ImageGrab.grab(all_screens=True)
        scale = QApplication.primaryScreen().devicePixelRatio()
        logical_w = int(full_screenshot.width / scale)
        logical_h = int(full_screenshot.height / scale)
        full_screenshot = full_screenshot.resize((logical_w, logical_h), Image.LANCZOS)
        
        crop_w = int(full_screenshot.width / zoom_factor)
        crop_h = int(full_screenshot.height / zoom_factor)
        left = max(0, int(center_x - crop_w / 2))
        top = max(0, int(center_y - crop_h / 2))
        right = min(full_screenshot.width, left + crop_w)
        bottom = min(full_screenshot.height, top + crop_h)
        
        cropped = full_screenshot.crop((left, top, right, bottom))
        buffer = BytesIO()
        cropped.save(buffer, format='PNG')
        self.show()
        return base64.b64encode(buffer.getvalue()).decode('utf-8')
'''

new_lines = []
for i, line in enumerate(lines):
    new_lines.append(line)
    if 'return float(pos.x), float(pos.y)' in line and i > 0 and 'get_pointer_position_logical' in ''.join(lines[max(0,i-10):i]):
        new_lines.append(crop_method + '\n')
        print("✓ Added crop_and_encode_region method")

lines = new_lines

# Change 3: Add confidence-based refinement logic
refinement_code = '''            # Confidence-based refinement: if confidence < 0.6, try zoomed re-analysis
            if confidence < 0.6 and not self.zoomed_refinement_attempted:
                self.zoomed_refinement_attempted = True
                self.add_status(f"🔍 Low confidence ({confidence:.2f}): requesting zoomed re-analysis...")
                zoomed_b64 = self.crop_and_encode_region(float(click_point[0]), float(click_point[1]), zoom_factor=2.5)
                self.conversation_history.append({
                    "role": "user",
                    "content": "I need more precise coordinates. Here is a zoomed-in view. Analyze and provide click_x, click_y in image_pixels (0,0 at top-left).",
                    "images": [zoomed_b64],
                })
                QTimer.singleShot(500, self.process_next_step)
                return
            
            self.zoomed_refinement_attempted = False

'''

new_lines = []
for i, line in enumerate(lines):
    new_lines.append(line)
    # Look for the pattern where we set current_target
    if 'confidence=confidence,' in line and i > 0:
        # Check if next lines have the automated confidence check
        if i+5 < len(lines) and 'AssistanceMode.AUTOMATED' in ''.join(lines[i:i+5]):
            # Insert refinement logic before the automated check
            new_lines.append('\n' + refinement_code)
            print("✓ Added confidence-based refinement logic")

lines = new_lines

# Write back
with open('screen_assistant.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("✓ All changes applied successfully")
