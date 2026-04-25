#!/usr/bin/env python3
"""Fix the syntax error in screen_assistant.py"""

with open('screen_assistant.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix the malformed ClickTarget initialization
bad_code = '''            self.current_target = ClickTarget(
                x=click_point[0],
                y=click_point[1],
                description=next_step,
                confidence=confidence,

            # Confidence-based refinement: if confidence < 0.6, try zoomed re-analysis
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

            )'''

good_code = '''            self.current_target = ClickTarget(
                x=click_point[0],
                y=click_point[1],
                description=next_step,
                confidence=confidence,
            )

            # Confidence-based refinement: if confidence < 0.6, try zoomed re-analysis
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
            
            self.zoomed_refinement_attempted = False'''

if bad_code in content:
    content = content.replace(bad_code, good_code)
    print("✓ Fixed ClickTarget initialization")
else:
    print("✗ Could not find bad code pattern")

with open('screen_assistant.py', 'w', encoding='utf-8') as f:
    f.write(content)
    
print("✓ File updated")
