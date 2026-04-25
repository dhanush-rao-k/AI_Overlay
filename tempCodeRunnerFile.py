#!/usr/bin/env python3
"""
Screen Assistant - AI-powered GUI automation with guided and automated modes
"""

import sys
import json
import time
import base64
import subprocess
import re
import platform
from io import BytesIO
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Tuple, List, Any, Dict
from enum import Enum

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QRadioButton, QButtonGroup, QSlider,
    QTextEdit, QFrame, QMessageBox, QDialog, QDialogButtonBox
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal, QRect, QPoint
from PyQt6.QtGui import QPixmap, QPainter, QPen, QColor, QScreen, QImage, QCursor

import pyautogui
import requests
from PIL import Image, ImageDraw, ImageChops, ImageStat
from PIL import ImageGrab


def enable_dpi_awareness() -> None:
    """Enable DPI awareness on Windows to align capture and click coordinates."""
    pass


class AssistanceMode(Enum):
    GUIDED = "guided"
    AUTOMATED = "automated"
    TASK_SCRIPT = "task_script"


class AutomationSpeed(Enum):
    FAST = 0
    MEDIUM = 1
    SLOW = 2


@dataclass
class ClickTarget:
    x: int
    y: int
    description: str
    confidence: float = 1.0


class OllamaWorker(QThread):
    """Worker thread for processing screen state with Ollama"""
    response_ready = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    
    def __init__(
        self,
        screenshot_b64: str,
        goal: str,
        history: List[dict],
        model: str = "llama3.2-vision",
        os_info: str = "",
        script_mode: bool = False,
        capture_width: int = 0,
        capture_height: int = 0,
    ):
        super().__init__()
        self.screenshot_b64 = screenshot_b64
        self.goal = goal
        self.history = history
        self.model = model
        self.os_info = os_info
        self.script_mode = script_mode
        self.capture_width = capture_width
        self.capture_height = capture_height
        self.ollama_url = "http://localhost:11434/api/chat"
        self.connect_timeout = 8
        self.read_timeout = 180
        self.max_retries = 2
        self.max_structured_retries = 2
        self.retrieval_knowledge = self.load_retrieval_knowledge()

    def load_retrieval_knowledge(self) -> Dict[str, Any]:
        """Load local troubleshooting knowledge used as lightweight retrieval context."""
        kb_path = Path(__file__).with_name("retrieval_knowledge.json")
        if not kb_path.exists():
            return {}
        try:
            with kb_path.open("r", encoding="utf-8") as kb_file:
                data = json.load(kb_file)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def build_retrieval_context(self) -> str:
        """Return concise retrieved snippets relevant to goal and OS."""
        if not self.retrieval_knowledge:
            return ""

        goal_lower = self.goal.lower()
        os_lower = self.os_info.lower()
        snippets: List[str] = []

        playbooks = self.retrieval_knowledge.get("playbooks", [])
        scored_playbooks: List[Tuple[int, Dict[str, Any]]] = []
        for item in playbooks:
            if not isinstance(item, dict):
                continue
            keywords = [str(k).lower() for k in item.get("keywords", [])]
            score = sum(1 for keyword in keywords if keyword in goal_lower)
            if score > 0:
                scored_playbooks.append((score, item))

        for _, playbook in sorted(scored_playbooks, key=lambda p: p[0], reverse=True)[:2]:
            title = str(playbook.get("title", "Playbook"))
            windows_steps = playbook.get("steps_windows", [])
            generic_steps = playbook.get("steps", [])
            chosen_steps = windows_steps if "windows" in os_lower and windows_steps else generic_steps
            step_text = "; ".join(str(s) for s in chosen_steps[:2])
            if step_text:
                snippets.append(f"- {title}: {step_text}")

        templates = self.retrieval_knowledge.get("os_templates", [])
        for template in templates:
            if not isinstance(template, dict):
                continue
            os_keys = [str(k).lower() for k in template.get("os_keywords", [])]
            task_keys = [str(k).lower() for k in template.get("task_keywords", [])]
            if os_keys and not any(k in os_lower for k in os_keys):
                continue
            if task_keys and not any(k in goal_lower for k in task_keys):
                continue
            label = str(template.get("title", "OS Template"))
            content = str(template.get("template", "")).strip()
            if content:
                snippets.append(f"- {label}: {content}")
            if len(snippets) >= 4:
                break

        safety_snippets = self.retrieval_knowledge.get("safety_snippets", [])
        for entry in safety_snippets[:2]:
            snippets.append(f"- Safety: {entry}")

        script_patterns = self.retrieval_knowledge.get("script_patterns", [])
        for entry in script_patterns[:2]:
            if isinstance(entry, str) and entry.strip():
                snippets.append(f"- Script pattern: {entry.strip()}")

        if not snippets:
            return ""

        return "Retrieved guidance:\n" + "\n".join(snippets[:6])

    def build_retry_feedback(self, response: Dict[str, Any]) -> str:
        """Create targeted retry guidance based on missing fields by action type."""
        if self.script_mode:
            script_type = str(response.get("script_type", "")).strip().lower()
            script_text = str(response.get("script", "")).strip()
            issues = []
            if script_type not in {"powershell", "python"}:
                issues.append("script_type must be powershell or python")
            if not script_text:
                issues.append("script must be non-empty")
            if response.get("completed") is True and script_text:
                issues.append("completed=true requires empty script")
            issue_text = "; ".join(issues) if issues else "script output format invalid"
            return (
                "Your script response was not usable: "
                f"{issue_text}. Return one short executable script for the next step."
            )

        action_type = str(response.get("action_type", "")).strip().lower()
        completed = response.get("completed") is True
        issues = []

        if completed:
            completion_evidence = str(response.get("completion_evidence", "")).strip()
            if not completion_evidence:
                issues.append("completed=true requires completion_evidence")

        if action_type == "click":
            if response.get("click_x") is None or response.get("click_y") is None:
                issues.append("click requires numeric click_x and click_y")
            if str(response.get("coordinate_space", "")).strip().lower() != "image_pixels":
                issues.append("click must use coordinate_space=image_pixels")
            if not str(response.get("target_confirmation", "")).strip():
                issues.append("click requires target_confirmation with region")
        elif action_type == "hotkey":
            if not str(response.get("hotkey", "")).strip():
                issues.append("hotkey action requires a concrete hotkey string")
            if not str(response.get("target_confirmation", "")).strip() and not completed:
                issues.append("hotkey requires target_confirmation of expected UI target")
        elif not completed:
            issues.append("if completed is false, action_type must be click or hotkey")

        issue_text = "; ".join(issues) if issues else "response missing strict action details"
        return (
            "Your last response was not actionable: "
            f"{issue_text}. Return exactly one next action in valid JSON."
        )

    def build_user_prompt(self, strict: bool = False) -> str:
        strict_rules = ""
        if strict:
            strict_rules = (
                "\nSTRICT MODE:\n"
                "- If completed is false, action_type must be click or hotkey.\n"
                "- Do not return action_type=none unless completed is true.\n"
                "- If action_type=hotkey, provide a concrete hotkey string.\n"
                "- If action_type=click, provide numeric click_x and click_y.\n"
                "- For click actions, coordinate_space must be image_pixels.\n"
                "- Always include target_confirmation and confidence.\n"
                "- If completed is true, include completion_evidence.\n"
            )

        os_context = f"System: {self.os_info}" if self.os_info else ""
        retrieval_context = self.build_retrieval_context()

        if self.script_mode:
            strict_script_rules = ""
            if strict:
                strict_script_rules = (
                    "\nSTRICT MODE:\n"
                    "- If completed is false, provide a non-empty script.\n"
                    "- Use script_type as powershell or python.\n"
                    "- Keep scripts short and focused on the next step only.\n"
                    "- Do not assume hardcoded install paths for apps.\n"
                )

            return f"""Analyze this screenshot and create a small script for the next step toward the goal.

{os_context}
Goal: {self.goal}
{retrieval_context}

Respond in JSON format:
{{
    "next_step": "Description of the next action to take",
    "script_type": "powershell|python|none",
    "script": "A short script for only the next step",
    "target_confirmation": "I see <target> at region (x1,y1)-(x2,y2)",
    "confidence": 0.0-1.0,
    "completed": true/false (is the goal achieved?),
    "completion_evidence": "How you know the goal is done",
    "reasoning": "Brief explanation of why this script"
}}

Rules:
- Return exactly one short script that performs only the next step.
- Prefer PowerShell on Windows for OS/UI tasks.
- Do not include markdown fences.
- If completed is true, script_type must be none and script empty.
- Include target_confirmation and confidence every time.
- Do not use hardcoded absolute app executable paths unless path existence is checked first.
- Prefer resilient launch methods (Start menu search, shell apps, or command discovery) over fixed paths.
{strict_script_rules}"""

        return f"""Analyze this screenshot and provide the next step to achieve the goal.

{os_context}
Goal: {self.goal}
Image size: {self.capture_width}x{self.capture_height}
{retrieval_context}

Respond in JSON format:
{{
    "next_step": "Description of the next action to take",
    "action_type": "click|hotkey|none",
    "click_x": X coordinate (or null if no click needed),
    "click_y": Y coordinate (or null if no click needed),
    "coordinate_space": "image_pixels|normalized|screen_pixels",
    "hotkey": "keyboard shortcut like ctrl+shift+g (or null)",
    "target_confirmation": "I see <target> at region (x1,y1)-(x2,y2)",
    "confidence": 0.0-1.0,
    "completed": true/false (is the goal achieved?),
    "completion_evidence": "How you know the goal is done",
    "reasoning": "Brief explanation of why this step"
}}

Rules:
- If completed is false, prefer an actionable step (click or hotkey).
- Use action_type=click with precise coordinates for visible UI targets.
- For click actions, coordinate_space must be image_pixels using origin (0,0 at top-left of image).
- Use action_type=hotkey when shortcut is clearly better.
- Consider the current OS and UI state when determining click coordinates.
- Include target_confirmation with a concrete target and region.
- Include confidence between 0 and 1.
- If completed is true, include completion_evidence.
{strict_rules}"""

    def request_step(self, messages: List[dict], strict: bool = False) -> Dict[str, Any]:
        current_message = {
            "role": "user",
            "content": self.build_user_prompt(strict=strict),
            "images": [self.screenshot_b64],
        }
        request_messages = messages + [current_message]

        payload = {
            "model": self.model,
            "messages": request_messages,
            "stream": False,
            "format": "json",
        }

        response = None
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                response = requests.post(
                    self.ollama_url,
                    json=payload,
                    timeout=(self.connect_timeout, self.read_timeout),
                )
                response.raise_for_status()
                break
            except requests.exceptions.ReadTimeout as err:
                last_error = err
                if attempt < self.max_retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise TimeoutError(
                    f"Ollama read timeout after {self.read_timeout}s. "
                    "The model may still be loading or system resources are constrained."
                )

        if response is None:
            raise RuntimeError(f"Failed to contact Ollama: {last_error}")
        result = response.json()
        assistant_message = result.get("message", {}).get("content", "{}")

        try:
            return json.loads(assistant_message)
        except json.JSONDecodeError:
            json_match = re.search(r'\{.*\}', assistant_message, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            raise ValueError("Could not parse JSON response from Ollama")

    def has_actionable_step(self, response: Dict[str, Any]) -> bool:
        if response.get("completed") is True:
            completion_evidence = str(response.get("completion_evidence", "")).strip()
            return bool(completion_evidence)

        if self.script_mode:
            script_type = str(response.get("script_type", "")).strip().lower()
            script_text = str(response.get("script", "")).strip()
            target_confirmation = str(response.get("target_confirmation", "")).strip()
            return script_type in {"powershell", "python"} and bool(script_text) and bool(target_confirmation)

        action_type = str(response.get("action_type", "")).strip().lower()
        if action_type == "hotkey":
            return bool(str(response.get("hotkey", "")).strip()) and bool(
                str(response.get("target_confirmation", "")).strip()
            )
        if action_type == "click":
            coordinate_space = str(response.get("coordinate_space", "")).strip().lower()
            target_confirmation = str(response.get("target_confirmation", "")).strip()
            return (
                response.get("click_x") is not None
                and response.get("click_y") is not None
                and coordinate_space == "image_pixels"
                and bool(target_confirmation)
            )

        return False
    
    def run(self):
        try:
            messages = self.history.copy()
            parsed_response = self.request_step(messages, strict=False)

            retry_count = 0
            while not self.has_actionable_step(parsed_response) and retry_count < self.max_structured_retries:
                messages.append({
                    "role": "assistant",
                    "content": json.dumps(parsed_response),
                })
                retry_message = self.build_retry_feedback(parsed_response)
                messages.append({
                    "role": "user",
                    "content": retry_message,
                })
                parsed_response = self.request_step(messages, strict=True)
                retry_count += 1

            self.response_ready.emit(parsed_response)
                    
        except Exception as e:
            self.error_occurred.emit(str(e))


class SecurityDialog(QDialog):
    """Dialog for confirming potentially dangerous actions"""
    def __init__(self, action_description: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Security Confirmation Required")
        self.setModal(True)
        
        layout = QVBoxLayout()
        
        warning_label = QLabel("⚠️ Security Lock Activated")
        warning_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #ff6b6b;")
        layout.addWidget(warning_label)
        
        description = QLabel(f"The system wants to perform:\n\n{action_description}\n\nDo you want to allow this action?")
        description.setWordWrap(True)
        layout.addWidget(description)
        
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Yes | QDialogButtonBox.StandardButton.No
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)


class OverlayWindow(QMainWindow):
    """Main overlay window for screen assistant"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Screen Assistant")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint)
        
        # State variables
        self.mode: Optional[AssistanceMode] = None
        self.speed: AutomationSpeed = AutomationSpeed.MEDIUM
        self.is_running = False
        self.current_goal = ""
        self.conversation_history = []
        self.security_lock = True
        self.model_name = "llama3.2-vision"
        self.no_click_streak = 0
        self.max_no_click_streak = 5
        self.model_output_healthy = True
        self.ollama_worker: Optional[OllamaWorker] = None
        self.current_target: Optional[ClickTarget] = None
        self.last_capture_bounds: Optional[Tuple[int, int, int, int]] = None
        self.last_capture_image_size: Optional[Tuple[int, int]] = None
        self.is_waiting_for_user_click = False
        self.last_left_click_down = False
        self.click_tolerance_px = 45
        self.initial_screenshot_b64: Optional[str] = None
        self.initial_screenshot_bounds: Optional[Tuple[int, int, int, int]] = None
        self.verified_screenshot_b64: Optional[str] = None
        self.click_confirms_completion = False  # True when waiting for click to confirm goal completion
        self.auto_execute_confidence_threshold = 0.72
        self.retry_streak_by_action: Dict[str, int] = {
            "click": 0,
            "hotkey": 0,
            "script": 0,
            "none": 0,
        }
        self.max_retry_by_action: Dict[str, int] = {
            "click": 4,
            "hotkey": 3,
            "script": 3,
            "none": 4,
        }
        
        # UI setup
        self.init_ui()
        self.setup_highlight_overlay()
        
        # Position window at top-right corner
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.width() - self.width() - 20, 20)
    
    def init_ui(self):
        """Initialize the user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title = QLabel("🤖 Screen Assistant")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #2c3e50;")
        layout.addWidget(title)
        
        # Separator
        separator1 = QFrame()
        separator1.setFrameShape(QFrame.Shape.HLine)
        separator1.setStyleSheet("background-color: #bdc3c7;")
        layout.addWidget(separator1)
        
        # Mode selection
        mode_label = QLabel("Select Mode:")
        mode_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(mode_label)
        
        self.mode_group = QButtonGroup()
        self.guided_radio = QRadioButton("🎯 Guided Assistance")
        self.guided_radio.setToolTip("AI suggests steps, you click to proceed")
        self.automated_radio = QRadioButton("⚡ Automated Assistance")
        self.automated_radio.setToolTip("AI executes steps automatically")
        self.script_radio = QRadioButton("🧩 Task Script Mode")
        self.script_radio.setToolTip("AI creates a small script for each step and asks for approval")
        
        self.mode_group.addButton(self.guided_radio)
        self.mode_group.addButton(self.automated_radio)
        self.mode_group.addButton(self.script_radio)
        
        layout.addWidget(self.guided_radio)
        layout.addWidget(self.automated_radio)
        layout.addWidget(self.script_radio)
        
        # Speed control (only for automated mode)
        self.speed_widget = QWidget()
        speed_layout = QVBoxLayout()
        speed_layout.setContentsMargins(0, 0, 0, 0)
        
        speed_label = QLabel("Automation Speed:")
        speed_label.setStyleSheet("font-weight: bold;")
        speed_layout.addWidget(speed_label)
        
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setMinimum(0)
        self.speed_slider.setMaximum(2)
        self.speed_slider.setValue(1)
        self.speed_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.speed_slider.setTickInterval(1)
        self.speed_slider.valueChanged.connect(self.on_speed_changed)
        speed_layout.addWidget(self.speed_slider)
        
        speed_labels_layout = QHBoxLayout()
        speed_labels_layout.addWidget(QLabel("🐢 Slow"))
        speed_labels_layout.addStretch()
        speed_labels_layout.addWidget(QLabel("⚖️ Medium"))
        speed_labels_layout.addStretch()
        speed_labels_layout.addWidget(QLabel("🚀 Fast"))
        speed_layout.addLayout(speed_labels_layout)
        
        self.speed_widget.setLayout(speed_layout)
        self.speed_widget.setVisible(False)
        layout.addWidget(self.speed_widget)
        
        # Goal input
        separator2 = QFrame()
        separator2.setFrameShape(QFrame.Shape.HLine)
        separator2.setStyleSheet("background-color: #bdc3c7;")
        layout.addWidget(separator2)
        
        goal_label = QLabel("Goal:")
        goal_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(goal_label)
        
        self.goal_input = QTextEdit()
        self.goal_input.setPlaceholderText("Enter what you want to accomplish...")
        self.goal_input.setMaximumHeight(80)
        layout.addWidget(self.goal_input)
        
        # Security lock toggle
        self.security_checkbox = QPushButton("🔒 Security Lock: ON")
        self.security_checkbox.setCheckable(True)
        self.security_checkbox.setChecked(True)
        self.security_checkbox.clicked.connect(self.toggle_security_lock)
        self.security_checkbox.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                padding: 8px;
                border-radius: 4px;
            }
            QPushButton:checked {
                background-color: #e74c3c;
            }
        """)
        layout.addWidget(self.security_checkbox)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.start_button = QPushButton("▶️ Start")
        self.start_button.clicked.connect(self.start_assistance)
        self.start_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 10px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        button_layout.addWidget(self.start_button)
        
        self.stop_button = QPushButton("⏹️ Stop")
        self.stop_button.clicked.connect(self.stop_assistance)
        self.stop_button.setEnabled(False)
        self.stop_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                padding: 10px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        button_layout.addWidget(self.stop_button)
        
        layout.addLayout(button_layout)
        
        # Status display
        separator3 = QFrame()
        separator3.setFrameShape(QFrame.Shape.HLine)
        separator3.setStyleSheet("background-color: #bdc3c7;")
        layout.addWidget(separator3)
        
        status_label = QLabel("Status:")
        status_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(status_label)
        
        self.status_display = QTextEdit()
        self.status_display.setReadOnly(True)
        self.status_display.setMaximumHeight(120)
        self.status_display.setStyleSheet("background-color: #ecf0f1; border: 1px solid #bdc3c7;")
        layout.addWidget(self.status_display)
        
        # Close button
        close_button = QPushButton("✕ Close")
        close_button.clicked.connect(self.close)
        close_button.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                border: none;
                padding: 6px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        layout.addWidget(close_button)
        
        central_widget.setLayout(layout)
        
        # Set window style
        self.setStyleSheet("""
            QMainWindow {
                background-color: white;
                border: 2px solid #3498db;
                border-radius: 8px;
            }
        """)
        
        self.setFixedWidth(400)
        
        # Connect mode selection
        self.guided_radio.toggled.connect(self.on_mode_changed)
        self.automated_radio.toggled.connect(self.on_mode_changed)
        self.script_radio.toggled.connect(self.on_mode_changed)
    
    def setup_highlight_overlay(self):
        """Setup the highlight overlay for showing click targets"""
        self.highlight_window = QWidget()
        self.highlight_window.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint | 
            Qt.WindowType.FramelessWindowHint | 
            Qt.WindowType.Tool
        )
        self.highlight_window.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.highlight_window.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        vx, vy, vw, vh = self.get_virtual_desktop_bounds()
        self.highlight_window.setGeometry(vx, vy, vw, vh)
        self.highlight_window.hide()

    def get_virtual_desktop_bounds(self) -> Tuple[int, int, int, int]:
        """Return the full virtual desktop bounds across all screens."""
        screens = QApplication.screens()
        if not screens:
            g = QApplication.primaryScreen().geometry()
            return g.x(), g.y(), g.width(), g.height()

        left = min(screen.geometry().x() for screen in screens)
        top = min(screen.geometry().y() for screen in screens)
        right = max(screen.geometry().x() + screen.geometry().width() for screen in screens)
        bottom = max(screen.geometry().y() + screen.geometry().height() for screen in screens)
        return left, top, right - left, bottom - top

    def get_capture_reference_bounds(self) -> Tuple[int, int, int, int]:
        """Return capture bounds in the same coordinate system as ImageGrab output."""
        return self.get_virtual_desktop_bounds()

    def get_dpi_scale(self) -> float:
        """Estimate physical-to-logical pixel scale for coordinate conversion."""
        if sys.platform != "win32":
            return 1.0

        try:
            _, _, physical_w, physical_h = self.get_capture_reference_bounds()
            _, _, logical_w, logical_h = self.get_virtual_desktop_bounds()

            if logical_w > 0 and logical_h > 0:
                scale_x = physical_w / logical_w
                scale_y = physical_h / logical_h
                scale = (scale_x + scale_y) / 2.0
                if 0.75 <= scale <= 4.0:
                    return scale
        except Exception:
            pass

        try:
            import ctypes
            user32 = ctypes.windll.user32
            dpi = int(user32.GetDpiForSystem())
            if dpi > 0:
                return dpi / 96.0
        except Exception:
            pass

        return 1.0

    def logical_to_physical(self, lx: float, ly: float) -> Tuple[float, float]:
        """Convert logical desktop coordinates to physical desktop coordinates."""
        vx, vy, vw, vh = self.get_capture_reference_bounds()
        lvx, lvy, lvw, lvh = self.get_virtual_desktop_bounds()

        if lvw <= 0 or lvh <= 0:
            return lx, ly

        px = vx + ((lx - lvx) * (vw / lvw))
        py = vy + ((ly - lvy) * (vh / lvh))
        return px, py

    def physical_to_logical(self, px: float, py: float) -> Tuple[float, float]:
        """Convert physical desktop coordinates to logical desktop coordinates."""
        vx, vy, vw, vh = self.get_capture_reference_bounds()
        lvx, lvy, lvw, lvh = self.get_virtual_desktop_bounds()

        if vw <= 0 or vh <= 0:
            return px, py

        lx = lvx + ((px - vx) * (lvw / vw))
        ly = lvy + ((py - vy) * (lvh / vh))
        return lx, ly

    def get_pyautogui_coordinate_space(self) -> str:
        """Infer whether pyautogui currently reports logical or physical coordinates."""
        try:
            qt_pos = QCursor.pos()
            pg_pos = pyautogui.position()

            if abs(pg_pos.x - qt_pos.x()) <= 3 and abs(pg_pos.y - qt_pos.y()) <= 3:
                return "logical"

            predicted_px, predicted_py = self.logical_to_physical(float(qt_pos.x()), float(qt_pos.y()))
            if abs(pg_pos.x - predicted_px) <= 8 and abs(pg_pos.y - predicted_py) <= 8:
                return "physical"
        except Exception:
            pass

        # Safe default: most desktop automation stacks align to logical coords in this app.
        return "logical"

    def get_pointer_position_logical(self) -> Tuple[float, float]:
        """Return current pointer position converted to logical desktop space."""
        pos = pyautogui.position()
        if self.get_pyautogui_coordinate_space() == "physical":
            return self.physical_to_logical(float(pos.x), float(pos.y))
        return float(pos.x), float(pos.y)
    
    def on_mode_changed(self):
        """Handle mode selection change"""
        if self.automated_radio.isChecked():
            self.speed_widget.setVisible(True)
            self.mode = AssistanceMode.AUTOMATED
        elif self.script_radio.isChecked():
            self.speed_widget.setVisible(False)
            self.mode = AssistanceMode.TASK_SCRIPT
        else:
            self.speed_widget.setVisible(False)
            self.mode = AssistanceMode.GUIDED
    
    def on_speed_changed(self, value):
        """Handle speed slider change"""
        self.speed = AutomationSpeed(value)
        speed_names = ["Slow (Visible)", "Medium (Balanced)", "Fast (Quick)"]
        self.add_status(f"Speed set to: {speed_names[value]}")
    
    def toggle_security_lock(self):
        """Toggle security lock on/off"""
        self.security_lock = self.security_checkbox.isChecked()
        status = "ON" if self.security_lock else "OFF"
        icon = "🔒" if self.security_lock else "🔓"
        self.security_checkbox.setText(f"{icon} Security Lock: {status}")
        self.add_status(f"Security lock turned {status}")
    
    def add_status(self, message: str):
        """Add message to status display"""
        timestamp = time.strftime("%H:%M:%S")
        self.status_display.append(f"[{timestamp}] {message}")
        # Auto-scroll to bottom
        cursor = self.status_display.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.status_display.setTextCursor(cursor)

    def parse_confidence(self, value: Any) -> float:
        """Normalize confidence to [0.0, 1.0] with a conservative default."""
        try:
            confidence = float(value)
        except (TypeError, ValueError):
            return 0.5
        return max(0.0, min(1.0, confidence))

    def get_action_type_retry_key(self, action_type: str) -> str:
        """Return normalized retry key for action types."""
        action_key = action_type.strip().lower()
        return action_key if action_key in self.retry_streak_by_action else "none"

    def reset_retry_for_action(self, action_type: str):
        """Reset retry streak for a specific action type."""
        key = self.get_action_type_retry_key(action_type)
        self.retry_streak_by_action[key] = 0

    def increment_retry_for_action(self, action_type: str) -> int:
        """Increment and return retry streak for a specific action type."""
        key = self.get_action_type_retry_key(action_type)
        self.retry_streak_by_action[key] += 1
        return self.retry_streak_by_action[key]

    def should_stop_for_action_retry(self, action_type: str) -> bool:
        """Check whether retries for this action type exceeded the configured max."""
        key = self.get_action_type_retry_key(action_type)
        return self.retry_streak_by_action[key] >= self.max_retry_by_action[key]

    def build_plain_next_action_line(
        self,
        action_type: str,
        click_point: Optional[Tuple[int, int]],
        hotkey: Optional[str],
    ) -> str:
        """Return plain-language line explaining the exact next action."""
        if action_type == "click" and click_point:
            return f"I will click at screen location ({click_point[0]}, {click_point[1]})."
        if action_type == "hotkey" and hotkey:
            return f"I will press the keyboard shortcut {hotkey}."
        return "I will re-check the screen and propose one concrete action."

    def is_risky_hotkey(self, hotkey: str) -> bool:
        """Check if a hotkey should require extra confirmation under security lock."""
        risky_hotkeys = {
            "alt+f4",
            "win+r",
            "win+x",
            "ctrl+alt+del",
            "shift+delete",
        }
        return hotkey.strip().lower() in risky_hotkeys

    def did_screen_change(self, before_b64: Optional[str], after_b64: Optional[str]) -> bool:
        """Determine whether screen changed meaningfully between two captures."""
        if not before_b64 or not after_b64:
            return True

        try:
            before_img = Image.open(BytesIO(base64.b64decode(before_b64))).convert("RGB")
            after_img = Image.open(BytesIO(base64.b64decode(after_b64))).convert("RGB")
            if before_img.size != after_img.size:
                return True

            diff = ImageChops.difference(before_img, after_img).convert("L")
            if diff.getbbox() is None:
                return False

            mean_diff = ImageStat.Stat(diff).mean[0] / 255.0
            return mean_diff >= 0.006
        except Exception:
            # If comparison fails, fail open so user flow can continue.
            return True

    def post_action_verification(self, action_type: str):
        """Verify the UI changed after action and apply action-type retry policy."""
        if not self.is_running:
            return

        self.add_status("🔍 Verifying result of the last action...")
        before = self.verified_screenshot_b64 or self.initial_screenshot_b64
        after = self.capture_screenshot()
        changed = self.did_screen_change(before, after)

        if changed:
            self.add_status("✅ Screen changed after action.")
            self.reset_retry_for_action(action_type)
            QTimer.singleShot(500, self.process_next_step)
            return

        streak = self.increment_retry_for_action(action_type)
        max_retry = self.max_retry_by_action[self.get_action_type_retry_key(action_type)]
        self.add_status(
            f"⚠️ No visible change after {action_type} (retry {streak}/{max_retry})."
        )

        self.conversation_history.append({
            "role": "user",
            "content": (
                f"The previous {action_type} did not visibly change the UI. "
                "Provide a different concrete next action with target_confirmation."
            ),
        })

        if self.should_stop_for_action_retry(action_type):
            QMessageBox.warning(
                self,
                "Action Retry Limit Reached",
                f"The assistant retried {action_type} without visible progress. "
                "Please rephrase the goal or switch to Guided mode."
            )
            self.stop_assistance()
            return

        QTimer.singleShot(900, self.process_next_step)

    def has_unchecked_absolute_path(self, script_type: str, script: str) -> bool:
        """Detect brittle scripts that rely on absolute paths without existence checks."""
        if script_type != "powershell":
            return False

        has_absolute_file_path = bool(
            re.search(r"-FilePath\s+[\"']?[A-Za-z]:\\", script, re.IGNORECASE)
        )
        if not has_absolute_file_path:
            return False

        has_guard = bool(re.search(r"Test-Path|Get-Command", script, re.IGNORECASE))
        return not has_guard

    def handle_script_execution_failure(self, failure_reason: str):
        """Recover from script errors by requesting a safer alternative script."""
        streak = self.increment_retry_for_action("script")
        max_retry = self.max_retry_by_action["script"]
        self.add_status(f"⏭️ Script failed, requesting safer retry ({streak}/{max_retry})...")

        self.conversation_history.append({
            "role": "user",
            "content": (
                "The previous script failed: "
                f"{failure_reason}. Provide a different short script for only the next step. "
                "Do not rely on hardcoded absolute install paths. "
                "If path-based launch is needed, check existence and provide fallback behavior."
            ),
        })

        if self.should_stop_for_action_retry("script"):
            QMessageBox.warning(
                self,
                "Script Retry Limit Reached",
                "Scripts failed repeatedly without progress. Please try Guided mode or rephrase the goal."
            )
            self.stop_assistance()
            return

        self.show()
        QTimer.singleShot(900, self.process_next_step)
    
    def start_assistance(self):
        """Start the assistance process"""
        if not self.mode:
            QMessageBox.warning(self, "No Mode Selected", "Please select Guided or Automated mode first.")
            return
        
        goal = self.goal_input.toPlainText().strip()
        if not goal:
            QMessageBox.warning(self, "No Goal", "Please enter a goal to accomplish.")
            return
        
        # Check if Ollama is running and choose a usable model
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=(3, 10))
            response.raise_for_status()
            models = response.json().get("models", [])
            selected_model, model_probe_message = self.select_working_model(models)
            if not selected_model:
                QMessageBox.critical(
                    self,
                    "No Usable Vision Model",
                    "Connected to Ollama, but no usable vision model could be loaded.\n\n"
                    f"Details: {model_probe_message}\n\n"
                    "Try:\n"
                    "- Close other GPU-heavy apps\n"
                    "- Restart Ollama\n"
                    "- Re-pull a vision model (e.g. ollama pull llava)"
                )
                return
            self.model_name = selected_model
            self.model_output_healthy = True
        except Exception as e:
            QMessageBox.critical(
                self, 
                "Ollama Not Available",
                f"Cannot connect to Ollama.\nPlease make sure Ollama is running on localhost:11434\n\nError: {str(e)}"
            )
            return
        
        self.current_goal = goal
        self.is_running = True
        self.conversation_history = []
        self.no_click_streak = 0
        self.click_confirms_completion = False
        self.retry_streak_by_action = {"click": 0, "hotkey": 0, "script": 0, "none": 0}
        
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.guided_radio.setEnabled(False)
        self.automated_radio.setEnabled(False)
        self.script_radio.setEnabled(False)
        self.goal_input.setEnabled(False)
        
        if self.mode == AssistanceMode.GUIDED:
            mode_name = "Guided"
        elif self.mode == AssistanceMode.AUTOMATED:
            mode_name = "Automated"
        else:
            mode_name = "Task Script"
        self.add_status(f"🚀 Starting {mode_name} mode...")
        self.add_status(f"Goal: {goal}")
        self.add_status(f"🧠 Using model: {self.model_name}")
        
        # Hide this window temporarily to capture clean screenshot
        QTimer.singleShot(500, self.process_next_step)
    
    def stop_assistance(self):
        """Stop the assistance process"""
        self.is_running = False
        self.click_confirms_completion = False
        self.retry_streak_by_action = {"click": 0, "hotkey": 0, "script": 0, "none": 0}
        
        if self.ollama_worker and self.ollama_worker.isRunning():
            self.ollama_worker.terminate()
            self.ollama_worker.wait()
        
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.guided_radio.setEnabled(True)
        self.automated_radio.setEnabled(True)
        self.script_radio.setEnabled(True)
        self.goal_input.setEnabled(True)
        
        self.hide_highlight()
        self.add_status("⏹️ Stopped")
    
    def capture_screenshot(self) -> str:
        """Capture current screen and return base64 encoded image"""
        # Temporarily hide overlay windows
        self.hide()
        self.highlight_window.hide()
        
        # Small delay to ensure windows are hidden
        QApplication.processEvents()
        time.sleep(0.2)
        
        # Capture the full virtual desktop (all monitors, including taskbar/system tray area).
        screenshot = ImageGrab.grab(all_screens=True)
        scale = QApplication.primaryScreen().devicePixelRatio()
        logical_w = int(screenshot.width / scale)
        logical_h = int(screenshot.height / scale)
        screenshot = screenshot.resize((logical_w, logical_h), Image.LANCZOS)
        vx, vy, vw, vh = self.get_capture_reference_bounds()
        self.last_capture_image_size = (screenshot.width, screenshot.height)
        # Keep capture bounds consistent with the actual image dimensions.
        vw = screenshot.width
        vh = screenshot.height
        self.last_capture_bounds = (vx, vy, vw, vh)
        
        # Show overlay again
        self.show()
        
        # Convert to base64
        buffer = BytesIO()
        screenshot.save(buffer, format='PNG')
        img_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        return img_b64
    
    def get_os_info(self) -> str:
        """Get current OS version and architecture info"""
        try:
            system = platform.system()
            release = platform.release()
            version = platform.version()
            arch = platform.machine()
            return f"{system} {release} ({version}) - {arch}"
        except Exception:
            return "Unknown OS"
    
    def process_next_step(self):
        """Process the next step with Ollama"""
        if not self.is_running:
            return
        
        self.add_status("📸 Capturing screen state...")
        screenshot_b64 = self.capture_screenshot()
        self.initial_screenshot_b64 = screenshot_b64
        self.initial_screenshot_bounds = self.last_capture_bounds
        
        self.add_status("🤔 Analyzing with AI...")
        
        # Create worker thread for Ollama with OS info
        os_info = self.get_os_info()
        capture_w, capture_h = self.last_capture_image_size or (0, 0)
        self.ollama_worker = OllamaWorker(
            screenshot_b64,
            self.current_goal,
            self.conversation_history,
            model=self.model_name,
            os_info=os_info,
            script_mode=(self.mode == AssistanceMode.TASK_SCRIPT),
            capture_width=capture_w,
            capture_height=capture_h,
        )
        self.ollama_worker.response_ready.connect(self.handle_ollama_response)
        self.ollama_worker.error_occurred.connect(self.handle_ollama_error)
        self.ollama_worker.start()

    def resolve_ollama_model(self, models: List[dict]) -> Optional[str]:
        """Choose an installed vision-capable Ollama model."""
        installed = [m.get("name", "") for m in models if m.get("name")]

        # Preferred order: the documented default first, then common fallback.
        preferred = ["llama3.2-vision", "llava", "llava:latest"]
        for preferred_model in preferred:
            if preferred_model in installed:
                return preferred_model
            for installed_model in installed:
                if installed_model.split(":", 1)[0] == preferred_model:
                    return installed_model

        # Last-resort heuristic: choose any model with a vision-ish name.
        for installed_model in installed:
            lower_name = installed_model.lower()
            if "vision" in lower_name or "llava" in lower_name:
                return installed_model

        return None

    def select_working_model(self, models: List[dict]) -> Tuple[Optional[str], str]:
        """Pick the first installed vision model that can load and return readable text."""
        installed = [m.get("name", "") for m in models if m.get("name")]
        if not installed:
            return None, "No models returned by Ollama"

        candidates: List[str] = []
        preferred = ["llama3.2-vision", "llava", "llava:latest"]
        for preferred_name in preferred:
            for installed_name in installed:
                base_name = installed_name.split(":", 1)[0]
                if installed_name == preferred_name or base_name == preferred_name:
                    if installed_name not in candidates:
                        candidates.append(installed_name)

        for installed_name in installed:
            lower_name = installed_name.lower()
            if ("vision" in lower_name or "llava" in lower_name) and installed_name not in candidates:
                candidates.append(installed_name)

        if not candidates:
            return None, "No vision-capable model found in Ollama tags"

        failures: List[str] = []
        for candidate in candidates:
            healthy, detail = self.probe_model_output_health(candidate)
            if healthy:
                return candidate, f"Using {candidate}"
            failures.append(f"{candidate}: {detail}")

        return None, "; ".join(failures)
    
    def verify_and_execute_action(self):
        """Verify current screen state and execute the planned action"""
        if not self.is_running or not self.current_target:
            return
        
        self.add_status("📸 Verifying current screen state...")
        current_screenshot_b64 = self.capture_screenshot()
        self.verified_screenshot_b64 = current_screenshot_b64
        
        # Compare initial and current state
        if self.initial_screenshot_b64 == current_screenshot_b64:
            self.add_status("✅ Screen state unchanged, proceeding with action...")
        else:
            self.add_status("⚠️ Screen state changed since analysis, using original coordinates...")
        
        # Execute action based on original coordinates
        if self.current_target:
            if self.mode == AssistanceMode.GUIDED:
                self.show_highlight(self.current_target)
                self.wait_for_guided_click()
            else:
                delay = self.get_automation_delay()
                self.add_status(f"⏱️ Executing in {delay/1000:.1f}s...")
                QTimer.singleShot(delay, self.execute_click)
    
    def handle_ollama_response(self, response: dict):
        """Handle response from Ollama"""
        if not self.is_running:
            return

        if self.mode == AssistanceMode.TASK_SCRIPT:
            self.handle_task_script_response(response)
            return
        
        next_step = response.get("next_step", "No step provided")
        action_type = str(response.get("action_type", "")).strip().lower()
        click_x = response.get("click_x")
        click_y = response.get("click_y")
        coordinate_space = str(response.get("coordinate_space", "")).strip().lower()
        hotkey = response.get("hotkey")
        completed = response.get("completed", False)
        reasoning = response.get("reasoning", "")
        target_confirmation = str(response.get("target_confirmation", "")).strip()
        completion_evidence = str(response.get("completion_evidence", "")).strip()
        confidence = self.parse_confidence(response.get("confidence"))

        click_point = self.parse_click_coordinates(click_x, click_y, coordinate_space=coordinate_space)
        normalized_hotkey = self.normalize_hotkey(
            hotkey if isinstance(hotkey, str) else self.extract_hotkey_from_text(next_step)
        )
        if not action_type:
            if click_point:
                action_type = "click"
            elif normalized_hotkey:
                action_type = "hotkey"
            else:
                action_type = "none"
        
        self.add_status(f"💡 Next step: {next_step}")
        if reasoning:
            self.add_status(f"   Reasoning: {reasoning}")
        if target_confirmation:
            self.add_status(f"👁️ Target: {target_confirmation}")
        self.add_status(f"📊 Confidence: {confidence:.2f}")
        self.add_status(
            f"➡️ What I will do next: {self.build_plain_next_action_line(action_type, click_point, normalized_hotkey)}"
        )
        
        # Update conversation history
        self.conversation_history.append({
            "role": "assistant",
            "content": json.dumps(response)
        })
        
        if completed:
            if not completion_evidence:
                streak = self.increment_retry_for_action("none")
                max_retry = self.max_retry_by_action["none"]
                self.add_status(
                    f"⏭️ Completion missing evidence (attempt {streak}/{max_retry}), retrying..."
                )
                self.conversation_history.append({
                    "role": "user",
                    "content": (
                        "If completed is true, include completion_evidence. "
                        "Otherwise provide one actionable next step with target_confirmation."
                    ),
                })
                if self.should_stop_for_action_retry("none"):
                    self.stop_assistance()
                    return
                QTimer.singleShot(900, self.process_next_step)
                return

            self.no_click_streak = 0
            self.reset_retry_for_action("none")
            self.add_status("✅ Goal achieved!")
            self.add_status(f"🧾 Completion evidence: {completion_evidence}")

            # Always show target highlight before final completion when click coordinates are available.
            if click_point:
                self.current_target = ClickTarget(
                    x=click_point[0],
                    y=click_point[1],
                    description=next_step
                )
                self.show_highlight(self.current_target)
                self.add_status("👆 Final target location shown before completion.")
                if self.mode == AssistanceMode.GUIDED:
                    self.click_confirms_completion = True
                    QTimer.singleShot(300, self.wait_for_guided_click)
                else:
                    QTimer.singleShot(1300, self.stop_assistance)
            else:
                self.stop_assistance()
            return
        
        if action_type == "hotkey" and normalized_hotkey:
            self.no_click_streak = 0
            self.reset_retry_for_action("hotkey")
            if self.security_lock and self.is_risky_hotkey(normalized_hotkey):
                confirm = QMessageBox.question(
                    self,
                    "Security Confirmation",
                    f"Potentially risky hotkey detected: {normalized_hotkey}.\n\nAllow execution?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if confirm != QMessageBox.StandardButton.Yes:
                    self.add_status("🛑 Risky hotkey blocked by security lock")
                    self.stop_assistance()
                    return

            if self.mode == AssistanceMode.GUIDED or confidence < self.auto_execute_confidence_threshold:
                confirm = QMessageBox.question(
                    self,
                    "Execute Hotkey",
                    (
                        f"AI suggests hotkey: {normalized_hotkey}.\n"
                        f"Confidence: {confidence:.2f}\n\nExecute now?"
                    ),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if confirm != QMessageBox.StandardButton.Yes:
                    self.add_status("🛑 Hotkey cancelled by user")
                    self.stop_assistance()
                    return
            self.execute_hotkey(normalized_hotkey)
            return

        if action_type == "click" and click_point is not None:
            if coordinate_space != "image_pixels":
                streak = self.increment_retry_for_action("click")
                max_retry = self.max_retry_by_action["click"]
                self.add_status(
                    f"⏭️ Rejected click: coordinate_space must be image_pixels (attempt {streak}/{max_retry})."
                )
                self.conversation_history.append({
                    "role": "user",
                    "content": "For click actions, coordinate_space must be image_pixels with target_confirmation.",
                })
                if self.should_stop_for_action_retry("click"):
                    self.stop_assistance()
                    return
                QTimer.singleShot(900, self.process_next_step)
                return

            if not target_confirmation:
                streak = self.increment_retry_for_action("click")
                max_retry = self.max_retry_by_action["click"]
                self.add_status(
                    f"⏭️ Rejected click: missing target confirmation (attempt {streak}/{max_retry})."
                )
                self.conversation_history.append({
                    "role": "user",
                    "content": "Include target_confirmation like: I see icon X at region (x1,y1)-(x2,y2).",
                })
                if self.should_stop_for_action_retry("click"):
                    self.stop_assistance()
                    return
                QTimer.singleShot(900, self.process_next_step)
                return

            self.no_click_streak = 0
            self.click_confirms_completion = False
            self.reset_retry_for_action("click")
            self.current_target = ClickTarget(
                x=click_point[0],
                y=click_point[1],
                description=next_step,
                confidence=confidence,
            )

            if self.mode == AssistanceMode.AUTOMATED and confidence < self.auto_execute_confidence_threshold:
                self.add_status(
                    "🧭 Low confidence: switching to guided confirmation for this click."
                )
                self.show_highlight(self.current_target)
                self.wait_for_guided_click()
                return

            # Verify screen state before executing
            QTimer.singleShot(200, self.verify_and_execute_action)
        else:
            # Guard against model stalls where it repeatedly returns no action.
            self.no_click_streak += 1
            none_retry = self.increment_retry_for_action("none")
            self.add_status(
                f"⏭️ No actionable step (attempt {self.no_click_streak}/{self.max_no_click_streak}, none-retry {none_retry}/{self.max_retry_by_action['none']}), retrying..."
            )

            if self.no_click_streak >= 2:
                self.conversation_history.append({
                    "role": "user",
                    "content": (
                        "If the goal is not complete, provide exact click_x and click_y in the next response. "
                        "Only return completed=true if the goal is fully done."
                    ),
                })

            if self.no_click_streak >= self.max_no_click_streak:
                self.add_status("🛑 Stopped: AI returned no click repeatedly.")
                QMessageBox.warning(
                    self,
                    "No-Action Loop Detected",
                    "The AI repeatedly returned 'no click needed' without completing the goal.\n\n"
                    "Try rephrasing the goal with a click-focused first step or switch modes."
                )
                self.stop_assistance()
                return

            if self.should_stop_for_action_retry("none"):
                self.add_status("🛑 Stopped: non-action retry limit reached.")
                self.stop_assistance()
                return

            QTimer.singleShot(1000, self.process_next_step)

    def parse_click_coordinates(
        self,
        click_x: Any,
        click_y: Any,
        coordinate_space: str = "",
    ) -> Optional[Tuple[int, int]]:
        """Parse strict image-pixel click coordinates and map them to screen coordinates."""
        try:
            x = float(click_x)
            y = float(click_y)
        except (TypeError, ValueError):
            return None

        if coordinate_space.strip().lower() != "image_pixels":
            return None

        vx, vy, vw, vh = self.get_capture_reference_bounds()
        lvx, lvy, lvw, lvh = self.get_virtual_desktop_bounds()
        if self.last_capture_bounds:
            left, top, _, _ = self.last_capture_bounds
        else:
            left, top, _, _ = vx, vy, vw, vh

        physical_x = left + x
        physical_y = top + y

        scale = QApplication.primaryScreen().devicePixelRatio()
        x = physical_x / scale
        y = physical_y / scale

        # Clamp using logical desktop bounds.
        x_int = int(round(max(lvx, min(lvx + lvw - 1, x))))
        y_int = int(round(max(lvy, min(lvy + lvh - 1, y))))
        return x_int, y_int

    def handle_task_script_response(self, response: dict):
        """Handle script-mode response from Ollama."""
        next_step = response.get("next_step", "No step provided")
        script_type = str(response.get("script_type", "none")).strip().lower()
        script = str(response.get("script", "")).strip()
        completed = response.get("completed", False)
        reasoning = response.get("reasoning", "")
        target_confirmation = str(response.get("target_confirmation", "")).strip()
        completion_evidence = str(response.get("completion_evidence", "")).strip()
        confidence = self.parse_confidence(response.get("confidence"))

        self.add_status(f"💡 Next step: {next_step}")
        if reasoning:
            self.add_status(f"   Reasoning: {reasoning}")
        if target_confirmation:
            self.add_status(f"👁️ Target: {target_confirmation}")
        self.add_status(f"📊 Confidence: {confidence:.2f}")
        self.add_status("➡️ What I will do next: I will run one short script step.")

        self.conversation_history.append({
            "role": "assistant",
            "content": json.dumps(response)
        })

        if completed:
            if not completion_evidence:
                script_retry = self.increment_retry_for_action("script")
                max_retry = self.max_retry_by_action["script"]
                self.add_status(
                    f"⏭️ Completion missing evidence (attempt {script_retry}/{max_retry}), retrying..."
                )
                self.conversation_history.append({
                    "role": "user",
                    "content": (
                        "If completed is true, include completion_evidence. "
                        "Otherwise provide one executable script step with target_confirmation."
                    ),
                })
                if self.should_stop_for_action_retry("script"):
                    self.stop_assistance()
                    return
                QTimer.singleShot(900, self.process_next_step)
                return

            self.no_click_streak = 0
            self.add_status("✅ Goal achieved!")
            self.add_status(f"🧾 Completion evidence: {completion_evidence}")
            self.reset_retry_for_action("script")
            self.stop_assistance()
            return

        if script_type not in {"powershell", "python"} or not script or not target_confirmation:
            self.no_click_streak += 1
            script_retry = self.increment_retry_for_action("script")
            max_retry = self.max_retry_by_action["script"]
            self.add_status(
                f"⏭️ No usable script (attempt {self.no_click_streak}/{self.max_no_click_streak}, script-retry {script_retry}/{max_retry}), retrying..."
            )

            if self.no_click_streak >= self.max_no_click_streak:
                QMessageBox.warning(
                    self,
                    "Script Loop Detected",
                    "The AI repeatedly returned no executable script."
                )
                self.stop_assistance()
                return

            if self.should_stop_for_action_retry("script"):
                self.stop_assistance()
                return

            QTimer.singleShot(1000, self.process_next_step)
            return

        self.no_click_streak = 0
        self.reset_retry_for_action("script")

        if self.security_lock:
            preview = script if len(script) <= 1200 else script[:1200] + "\n..."
            dialog = SecurityDialog(f"{script_type} script:\n\n{preview}", self)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                self.add_status("🛑 Script blocked by security lock")
                self.stop_assistance()
                return

        self.execute_task_script(script_type, script)

    def execute_task_script(self, script_type: str, script: str):
        """Execute one short AI-generated script step."""
        if not self.is_running:
            return

        if self.has_unchecked_absolute_path(script_type, script):
            self.add_status("⚠️ Script uses unchecked absolute path; requesting safer script.")
            self.handle_script_execution_failure("unchecked absolute executable path")
            return

        self.hide_highlight()
        self.hide()
        time.sleep(0.2)

        self.add_status(f"🧩 Executing {script_type} script...")
        try:
            if script_type == "powershell":
                result = subprocess.run(
                    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
            elif script_type == "python":
                result = subprocess.run(
                    [sys.executable, "-c", script],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
            else:
                self.add_status(f"❌ Unsupported script type: {script_type}")
                self.stop_assistance()
                return

            if result.stdout.strip():
                self.add_status(f"📤 Output: {result.stdout.strip()[:200]}")
            if result.stderr.strip():
                self.add_status(f"⚠️ Script stderr: {result.stderr.strip()[:200]}")

            if result.returncode != 0:
                self.add_status(f"❌ Script failed with exit code {result.returncode}")
                failure_excerpt = result.stderr.strip()[:300] or result.stdout.strip()[:300] or "non-zero exit"
                self.handle_script_execution_failure(failure_excerpt)
                return

        except subprocess.TimeoutExpired:
            self.add_status("❌ Script execution timed out")
            self.handle_script_execution_failure("script timeout")
            return
        except Exception as e:
            self.add_status(f"❌ Script execution error: {e}")
            self.handle_script_execution_failure(str(e))
            return
        finally:
            self.show()

        QTimer.singleShot(1200, lambda: self.post_action_verification("script"))

    def wait_for_guided_click(self):
        """Wait for the user's next physical click and check if it matches the target area."""
        if not self.current_target or not self.is_running:
            return

        self.is_waiting_for_user_click = True
        self.last_left_click_down = self.is_left_mouse_pressed()
        self.add_status("👆 Click the highlighted target")
        QTimer.singleShot(80, self.poll_guided_click)

    def is_left_mouse_pressed(self) -> bool:
        """Check left mouse button state on Windows."""
        if sys.platform != "win32":
            return False
        try:
            import ctypes
            return bool(ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000)
        except Exception:
            return False

    def poll_guided_click(self):
        """Poll for a user click and verify if it was on the indicated target."""
        if not self.is_waiting_for_user_click or not self.current_target or not self.is_running:
            return

        now_down = self.is_left_mouse_pressed()
        # Rising edge: mouse transitioned from up to down.
        if now_down and not self.last_left_click_down:
            pointer_x, pointer_y = self.get_pointer_position_logical()
            dx = pointer_x - self.current_target.x
            dy = pointer_y - self.current_target.y
            dist2 = dx * dx + dy * dy

            self.is_waiting_for_user_click = False
            self.hide_highlight()
            if dist2 <= (self.click_tolerance_px * self.click_tolerance_px):
                self.add_status("✅ Target click detected")
            else:
                self.add_status("↪️ Clicked elsewhere, re-analyzing screen")

            # If this click was just confirming completion, stop now
            if self.click_confirms_completion:
                self.add_status("✅ Closed goal window")
                self.stop_assistance()
            else:
                if dist2 <= (self.click_tolerance_px * self.click_tolerance_px):
                    QTimer.singleShot(700, lambda: self.post_action_verification("click"))
                else:
                    QTimer.singleShot(700, self.process_next_step)
            return

        self.last_left_click_down = now_down
        QTimer.singleShot(80, self.poll_guided_click)

    def extract_hotkey_from_text(self, text: str) -> Optional[str]:
        """Extract a hotkey pattern like ctrl+shift+g from free-form text."""
        if not text:
            return None
        match = re.search(r"([a-zA-Z]+(?:\+[a-zA-Z0-9]+)+)", text)
        if not match:
            return None
        return match.group(1)

    def normalize_hotkey(self, hotkey: Optional[str]) -> Optional[str]:
        """Normalize simple hotkey strings to pyautogui-compatible format."""
        if not hotkey:
            return None

        tokens = [part.strip().lower() for part in hotkey.split("+") if part.strip()]
        if not tokens:
            return None

        token_map = {
            "control": "ctrl",
            "ctl": "ctrl",
            "option": "alt",
            "return": "enter",
            "escape": "esc",
            "command": "win",
        }
        normalized = [token_map.get(token, token) for token in tokens]
        return "+".join(normalized)

    def probe_model_output_health(self, model_name: str) -> Tuple[bool, str]:
        """Probe model with a tiny request and ensure response is readable text."""
        try:
            payload = {
                "model": model_name,
                "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
                "stream": False,
            }
            response = requests.post("http://localhost:11434/api/chat", json=payload, timeout=(5, 45))
            if response.status_code >= 400:
                body = response.text[:200].replace("\n", " ")
                if "model failed to load" in body.lower():
                    return False, "model failed to load (likely resource limits)"
                return False, f"HTTP {response.status_code}: {body}"
            content = response.json().get("message", {}).get("content", "")

            if not isinstance(content, str) or not content:
                return False, "empty model response"

            printable = sum(1 for ch in content if ch.isprintable() and ch not in "\x0b\x0c")
            ratio = printable / max(len(content), 1)
            has_letter = any(ch.isalpha() for ch in content)
            if ratio >= 0.8 and has_letter:
                return True, "ok"
            return False, "unreadable model output"
        except Exception:
            return False, "health probe request failed"

    def execute_hotkey(self, hotkey: str):
        """Execute a keyboard shortcut and continue the loop."""
        if not self.is_running:
            return

        keys = [k.strip() for k in hotkey.split("+") if k.strip()]
        if not keys:
            self.add_status("❌ Cannot execute empty hotkey")
            self.stop_assistance()
            return

        self.hide_highlight()
        self.hide()
        time.sleep(0.2)

        self.add_status(f"⌨️ Sending hotkey: {hotkey}")
        pyautogui.hotkey(*keys)

        self.show()
        wait_time = 1000 if self.speed == AutomationSpeed.FAST else 2000
        QTimer.singleShot(wait_time, lambda: self.post_action_verification("hotkey"))
    
    def handle_ollama_error(self, error_msg: str):
        """Handle error from Ollama"""
        self.add_status(f"❌ Error: {error_msg}")
        error_lower = error_msg.lower()
        if "read timeout" in error_lower or "timed out" in error_lower:
            QMessageBox.critical(
                self,
                "Ollama Timeout",
                "Ollama took too long to respond.\n\n"
                "Try:\n"
                "- Wait for the model to finish loading, then retry\n"
                "- Close GPU-intensive apps\n"
                "- Use a smaller vision model"
            )
        elif "model failed to load" in error_lower or "http error 500" in error_lower:
            QMessageBox.critical(
                self,
                "Model Load Failed",
                "Ollama could not load the selected model (often GPU/VRAM resource limits).\n\n"
                "Try:\n"
                "- Close other GPU-intensive apps\n"
                "- Restart Ollama\n"
                "- Use a smaller vision model"
            )
        else:
            QMessageBox.critical(self, "AI Error", f"Error processing with Ollama:\n{error_msg}")
        self.stop_assistance()
    
    def show_highlight(self, target: ClickTarget):
        """Show highlight overlay at target position"""
        vx, vy, vw, vh = self.get_virtual_desktop_bounds()
        self.highlight_window.setGeometry(vx, vy, vw, vh)
        local_x = target.x - vx
        local_y = target.y - vy
        
        # Create a transparent pixmap
        pixmap = QPixmap(vw, vh)
        pixmap.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw crosshair
        pen = QPen(QColor(255, 0, 0, 200))
        pen.setWidth(3)
        painter.setPen(pen)
        
        size = 40
        painter.drawEllipse(local_x - size, local_y - size, size * 2, size * 2)
        painter.drawLine(local_x - size - 10, local_y, local_x + size + 10, local_y)
        painter.drawLine(local_x, local_y - size - 10, local_x, local_y + size + 10)
        
        # Draw label background
        label_x = local_x + 50
        label_y = local_y - 20
        label_text = target.description[:50]
        
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 180))
        painter.drawRoundedRect(label_x - 5, label_y - 20, len(label_text) * 8, 30, 5, 5)
        
        # Draw label text
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(label_x, label_y, label_text)
        
        painter.end()
        
        # Show the overlay
        label = QLabel(self.highlight_window)
        label.setPixmap(pixmap)
        label.setGeometry(0, 0, vw, vh)
        label.show()
        
        self.highlight_window.show()
        self.highlight_window.raise_()
    
    def hide_highlight(self):
        """Hide the highlight overlay"""
        self.highlight_window.hide()
    
    def get_automation_delay(self) -> int:
        """Get delay in milliseconds based on speed setting"""
        delays = {
            AutomationSpeed.SLOW: 3000,    # 3 seconds
            AutomationSpeed.MEDIUM: 1500,  # 1.5 seconds
            AutomationSpeed.FAST: 500      # 0.5 seconds
        }
        return delays[self.speed]
    
    def execute_click(self):
        """Execute the click action"""
        if not self.current_target or not self.is_running:
            return
        
        # Security check
        if self.security_lock:
            # Check if click is in dangerous area (e.g., system buttons, terminal close)
            if self.is_dangerous_click(self.current_target):
                dialog = SecurityDialog(self.current_target.description, self)
                if dialog.exec() != QDialog.DialogCode.Accepted:
                    self.add_status("🛑 Action blocked by security lock")
                    self.stop_assistance()
                    return
        
        self.hide_highlight()
        
        # Hide overlay temporarily
        self.hide()
        time.sleep(0.2)
        
        # Execute click
        click_x = float(self.current_target.x)
        click_y = float(self.current_target.y)
        if self.get_pyautogui_coordinate_space() == "physical":
            click_x, click_y = self.logical_to_physical(click_x, click_y)

        self.add_status(
            f"🖱️ Clicking at ({int(click_x)}, {int(click_y)}) [{self.get_pyautogui_coordinate_space()} space]"
        )
        pyautogui.click(int(click_x), int(click_y))
        
        # Show overlay again
        self.show()
        
        # Wait a bit for UI to respond
        wait_time = 1000 if self.speed == AutomationSpeed.FAST else 2000
        QTimer.singleShot(wait_time, lambda: self.post_action_verification("click"))
    
    def is_dangerous_click(self, target: ClickTarget) -> bool:
        """Check if a click target is potentially dangerous"""
        dangerous_keywords = [
            'delete', 'remove', 'format', 'erase', 'close window',
            'shutdown', 'restart', 'logout', 'terminate', 'kill',
            'uninstall', 'reset', 'clear all', 'rm -rf', 'sudo'
        ]
        
        description_lower = target.description.lower()
        return any(keyword in description_lower for keyword in dangerous_keywords)
    
    def mousePressEvent(self, event):
        """Handle mouse press for guided mode confirmation"""
        # Guided mode click validation is handled by global click polling.
        super().mousePressEvent(event)


def main():
    """Main application entry point"""
    enable_dpi_awareness()
    app = QApplication(sys.argv)
    
    # Check dependencies
    try:
        import pyautogui
        import requests
        from PIL import Image
    except ImportError as e:
        QMessageBox.critical(
            None,
            "Missing Dependencies",
            f"Missing required package: {str(e)}\n\n"
            "Please install: pip install pyautogui requests pillow PyQt6"
        )
        sys.exit(1)
    
    # Create and show overlay
    overlay = OverlayWindow()
    overlay.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
