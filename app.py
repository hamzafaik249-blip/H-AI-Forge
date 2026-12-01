# H&AI Forge V6 — Arduino Engineering Assistant
# Run locally: pip install -U gradio
# Then: python app.py
#
# IMPORTANT:
# - Set DEVELOPER_EMAIL and ADMIN_PASSWORD as environment variables.
# - Do NOT put passwords/API keys directly in this file.
# - This version uses a local rule-based Arduino assistant. A real AI model
#   requires a provider API key and a separate integration.
# - Cash payments are recorded/activated manually by the developer.

import os
import re
import hmac
import html
import sqlite3
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import gradio as gr

APP_NAME = "H&AI Forge V6"

# Integrated knowledge structures extracted from the original Untitled0.ipynb.
KNOWLEDGE_LIBRARY = {'Hardware & Sensors': {'arduino': {'en': 'Arduino Uno (Main Board Controller)',
                                    'ar': 'لوحة أردوينو أونو (المتحكم الرئيسي)'},
                        'ultrasonic': {'en': 'Ultrasonic Sensor HC-SR04 (Distance Measurement)',
                                       'ar': 'مستشعر الموجات فوق الصوتية HC-SR04 (قياس المسافات)'},
                        'ldr': {'en': 'LDR (Photoresistor Light Sensor)',
                                'ar': 'حساس الضوء المقاوم الضوئي (LDR)'},
                        'led': {'en': 'LED Indicator (Status Display)',
                                'ar': 'مؤشر ضوئي LED (لعرض الحالة)'},
                        'buzzer': {'en': 'Piezo Buzzer (Sound Alert)',
                                   'ar': 'الجرس الصوتي (تنبيه نغمي)'},
                        'button': {'en': 'Push Button (Toggle Control)',
                                   'ar': 'زر ضاغط (مفتاح للتحكم)'}},
 'Programming Structures': {'for_loop': {'en': 'For Loop (Structured Iterations)',
                                         'ar': 'حلقة التكرار For (تكرار منظم)'},
                            'while_loop': {'en': 'While Loop (Conditional Loop Guard)',
                                           'ar': 'حلقة التكرار While (حارس مشروط)'},
                            'arrays': {'en': 'Arrays (Multi-element Data Collections)',
                                       'ar': 'المصفوفات (تخزين بيانات متعددة)'},
                            'functions': {'en': 'Custom Functions (Modular Engineering code)',
                                          'ar': 'الدوال المخصصة (تنظيم برمجي للتعليمات)'},
                            'variables': {'en': 'Variables & Dynamic Storage',
                                          'ar': 'المتغيرات ومساحات التخزين الديناميكية'},
                            'constants': {'en': 'Constants (Static Pin / Threshold Assignments)',
                                          'ar': 'الثوابت (تعيين المنافذ والقيم الثابتة)'},
                            'conditionals': {'en': 'Conditional Statements (if / else if / else)',
                                             'ar': 'الجمل الشرطية (if / else if / else)'},
                            'state_mgmt': {'en': 'State Management & Tracking Flags',
                                           'ar': 'إدارة الحالة وحفظ متغيرات النظام'}},
 'Timing & Control': {'millis': {'en': 'millis() (Non-blocking timing implementation)',
                                 'ar': 'دالة millis() (التوقيت غير المانع للتنفيذ)'},
                      'debouncing': {'en': 'Debounce Logic (Noise Elimination)',
                                     'ar': 'منطق منع تذبذب المفاتيح (فلترة الضوضاء)'},
                      'non_blocking': {'en': 'Non-blocking Task Scheduling',
                                       'ar': 'جدولة المهام غير المانعة للتنفيذ'},
                      'intervals': {'en': 'Defined Sampling Intervals',
                                    'ar': 'فترات أخذ العينات الزمنية المحددة'},
                      'transitions': {'en': 'State Transition Handlers',
                                      'ar': 'معالجات الانتقال بين حالات النظام'}},
 'Sensor & Reliability Tools': {'pulsein_timeout': {'en': 'pulseIn() Timeout Guard (Crash '
                                                          'Prevention)',
                                                    'ar': 'حارس المهلة لدالة pulseIn() (منع '
                                                          'الانهيار)'},
                                'invalid_reads': {'en': 'Invalid Read Guards (Sensor Outlier '
                                                        'Handling)',
                                                  'ar': 'حماية القراءات الخاطئة (تجنب القيم '
                                                        'الشاذة)'},
                                'input_validation': {'en': 'Input Validation Rules',
                                                     'ar': 'قواعد التحقق من صحة المدخلات'},
                                'error_handling': {'en': 'Sensor Error Handlers',
                                                   'ar': 'معالجات أخطاء الحساسات'},
                                'boundary_validation': {'en': 'Strict Boundary Validation '
                                                              '(Inclusive thresholds)',
                                                        'ar': 'التحقق الصارم من الحدود الشرطية '
                                                              'مسبقاً'}},
 'Output & Monitoring': {'serial_mon': {'en': 'Serial Monitor Status Output',
                                        'ar': 'مخرجات شاشة المراقب التسلسلي'},
                         'status_reporting': {'en': 'System Status Reports',
                                              'ar': 'تقارير حالة النظام الشاملة'},
                         'alert_patterns': {'en': 'Dynamic Alert Patterns',
                                            'ar': 'أنماط التنبيه المتغيرة ديناميكياً'}}}

HNAI_KNOWLEDGE_BASE = {'meta': {'name': 'H&AI Forge Arduino Knowledge Base', 'version': '5.0', 'board': 'Arduino Uno R3'},
 'components': {'HC-SR04': {'en': 'Ultrasonic Distance Sensor (HC-SR04)',
                            'ar': 'مستشعر المسافة بالموجات فوق الصوتية (HC-SR04)',
                            'type': 'sensor',
                            'pins': ['TRIG', 'ECHO'],
                            'functions': ['pulseIn', 'digitalWrite', 'digitalRead'],
                            'notes': {'en': 'Requires active-high pulse trigger. pulseIn timeout '
                                            'is highly recommended to prevent code hangs.',
                                      'ar': 'يتطلب نبضة تحفيزية عالية النشاط. ينصح بشدة بوضع مهلة '
                                            'زمنية لدالة pulseIn لتجنب تعليق الكود.'}},
                'LDR': {'en': 'LDR Photoresistor (Ambient Light Sensor)',
                        'ar': 'المقاومة الضوئية LDR (حساس الضوء المحيط)',
                        'type': 'sensor',
                        'pins': ['ANALOG_PIN'],
                        'functions': ['analogRead'],
                        'notes': {'en': 'Requires an external pull-down or pull-up voltage divider '
                                        'circuit to measure analog input.',
                                  'ar': 'يتطلب دائرة مجزئ جهد خارجية (مقاومة سحب لأسفل أو لأعلى) '
                                        'لقياس الجهد التماثلي.'}},
                'BUTTON': {'en': 'Push Button Toggle Switch',
                           'ar': 'مفتاح ضاغط ثنائي الحالة',
                           'type': 'input',
                           'pins': ['BUTTON_PIN'],
                           'functions': ['digitalRead'],
                           'notes': {'en': 'Using INPUT_PULLUP enables the internal '
                                           'microcontroller resistor. Button reads LOW when '
                                           'pressed.',
                                     'ar': 'استخدام INPUT_PULLUP يفعل مقاومة السحب الداخلية '
                                           'للمتحكم. يقرأ الزر قيمة منخفضة (LOW) عند الضغط.'}},
                'LED': {'en': 'LED Visual Indicator (Red, Yellow, Green)',
                        'ar': 'مؤشر ضوئي LED (أحمر، أصفر، أخضر)',
                        'type': 'actuator',
                        'pins': ['LED_PIN'],
                        'functions': ['digitalWrite', 'pinMode'],
                        'notes': {'en': 'Always connect inline with a suitable current-limiting '
                                        'resistor (e.g., 220 Ohm) to protect the LED.',
                                  'ar': 'يجب التوصيل دائما على التوالي مع مقاومة مناسبة للحد من '
                                        'التيار (مثل 220 أوم) لحماية الصمام.'}},
                'BUZZER': {'en': 'Piezo Buzzer (Sound Alert)',
                           'ar': 'طنان صوتي ثنائي النبرة (تنبيه مسموع)',
                           'type': 'actuator',
                           'pins': ['BUZZER_PIN'],
                           'functions': ['digitalWrite', 'tone', 'noTone'],
                           'notes': {'en': 'Ensure the buzzer type matches system voltage (5V for '
                                           'Uno) or use a transistor buffer if current exceeds '
                                           '20mA.',
                                     'ar': 'تأكد من توافق الطنان مع جهد النظام (5 فولت للأونو) أو '
                                           'استخدام ترانزستور عازل إذا تجاوز التيار 20 مللي '
                                           'أمبير.'}}}}

SMART_DEFAULTS = {'TRIG_PIN': 5,
 'ECHO_PIN': 4,
 'RED_LED': 8,
 'YELLOW_LED': 9,
 'GREEN_LED': 10,
 'BUZZER_PIN': 6,
 'BUTTON_PIN': 7,
 'LDR_PIN': 'A0',
 'PIR_PIN': 2,
 'BAUD_RATE': 9600,
 'LOWER_THRESHOLD': 15.0,
 'UPPER_THRESHOLD': 40.0}

DB_PATH = os.getenv("FORGE_DB_PATH", "forge_accounts_v6.db")
DEVELOPER_EMAIL = os.getenv("DEVELOPER_EMAIL", "").strip().lower()

# Three free generations in each ISO week.
FREE_WEEKLY_LIMIT = 3

# Suggested Egypt pricing (EGP); editable by the developer.
PLANS = {
    "Daily":   {"price": 10,  "days": 1},
    "Weekly":  {"price": 35,  "days": 7},
    "Monthly": {"price": 99,  "days": 30},
    "Annual":  {"price": 799, "days": 365},
}

# Arduino knowledge catalogue. Explanations are intentionally bilingual.
PARTS = {
    "LED": {
        "aliases": ["led", "لمبة", "ليد"],
        "pins": "LED anode (+) -> D8 through a 220–330Ω resistor; cathode (-) -> GND.",
        "pins_ar": "الرجل الطويلة (+) إلى D8 عبر مقاومة 220–330 أوم، والقصيرة (-) إلى GND.",
        "note": "Use a current-limiting resistor. Never connect an LED directly across 5V."
    },
    "Push button": {
        "aliases": ["button", "push button", "زر", "pushbutton"],
        "pins": "One side -> D2, the other side -> GND; use INPUT_PULLUP.",
        "pins_ar": "طرف إلى D2 والطرف الآخر إلى GND، واستخدم INPUT_PULLUP.",
        "note": "With INPUT_PULLUP, pressed reads LOW and released reads HIGH."
    },
    "Servo motor": {
        "aliases": ["servo", "servo motor", "سيرفو", "محرك سيرفو"],
        "pins": "Signal -> D9; power -> suitable 5V supply; GND -> common GND.",
        "pins_ar": "سلك الإشارة إلى D9، والتغذية إلى 5V مناسب، مع أرضي مشترك GND.",
        "note": "For larger servos, use a separate regulated supply and connect grounds together."
    },
    "HC-SR04 ultrasonic": {
        "aliases": ["hc-sr04", "ultrasonic", "ultrasonic sensor", "حساس الموجات", "حساس المسافة"],
        "pins": "VCC -> 5V, GND -> GND, TRIG -> D3, ECHO -> D4.",
        "pins_ar": "VCC إلى 5V، وGND إلى GND، وTRIG إلى D3، وECHO إلى D4.",
        "note": "Check voltage compatibility before connecting ECHO to a 3.3V board."
    },
    "LDR": {
        "aliases": ["ldr", "photoresistor", "light sensor", "حساس الضوء", "مقاومة ضوئية"],
        "pins": "Use an LDR and a fixed resistor as a voltage divider; midpoint -> A0.",
        "pins_ar": "كوّن مقسم جهد من LDR ومقاومة ثابتة، ووصل نقطة المنتصف إلى A0.",
        "note": "The exact reading direction depends on which side of the divider contains the LDR."
    },
    "Buzzer": {
        "aliases": ["buzzer", "طنان", "جرس"],
        "pins": "Positive -> D6, negative -> GND (for a small compatible buzzer).",
        "pins_ar": "الموجب إلى D6 والسالب إلى GND، إذا كان الطنان متوافقًا مع خرج اللوحة.",
        "note": "Use a transistor driver for buzzers that draw more current than a GPIO pin can supply."
    },
    "DHT11": {
        "aliases": ["dht11", "temperature humidity", "حساس الحرارة والرطوبة"],
        "pins": "VCC -> board-compatible supply, GND -> GND, DATA -> D7; check module pull-up.",
        "pins_ar": "VCC إلى التغذية المناسبة، وGND إلى الأرضي، وDATA إلى D7؛ افحص وجود مقاومة سحب.",
        "note": "Requires a compatible DHT library; sensor modules and bare sensors may differ."
    },
    "Relay module": {
        "aliases": ["relay", "relay module", "ريلاي", "مرحل"],
        "pins": "Logic input -> D5; VCC/GND according to the module specification.",
        "pins_ar": "دخل التحكم إلى D5، وVCC وGND حسب مواصفات وحدة الريلاي.",
        "note": "Mains electricity is hazardous. This assistant does not provide mains-wiring instructions; use a qualified adult/electrician."
    },
    "Potentiometer": {
        "aliases": ["potentiometer", "pot", "مقاومة متغيرة"],
        "pins": "Outer legs -> 5V and GND; middle wiper -> A1.",
        "pins_ar": "الرجلان الخارجيتان إلى 5V وGND، والرجل الوسطى إلى A1.",
        "note": "Read with analogRead(A1)."
    },
    "DC motor driver": {
        "aliases": ["l298n", "tb6612", "motor driver", "dc motor", "محرك dc", "درايفر موتور"],
        "pins": "Use a motor-driver module; connect logic pins to suitable digital/PWM pins and motor supply as specified by its datasheet.",
        "pins_ar": "استخدم وحدة قيادة للمحرك، ووصل إشارات التحكم بمخارج مناسبة، ومصدر المحرك حسب ورقة بيانات الوحدة.",
        "note": "Do not power a DC motor directly from an Arduino GPIO pin."
    },
}

def connect_db():
    con = sqlite3.connect(DB_PATH, timeout=20)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect_db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            email TEXT PRIMARY KEY,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            plan TEXT NOT NULL DEFAULT 'Free',
            expires_at TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS usage(
            email TEXT NOT NULL,
            week_key TEXT NOT NULL,
            count INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(email, week_key)
        );
        CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            event TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)

def now_utc():
    return datetime.now(timezone.utc)

def log_event(email, event):
    with connect_db() as con:
        con.execute(
            "INSERT INTO events(email,event,created_at) VALUES(?,?,?)",
            (email, event, now_utc().isoformat())
        )

def hash_password(password, salt_hex):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 250_000
    ).hex()

def get_user(email):
    with connect_db() as con:
        return con.execute("SELECT * FROM users WHERE email=?", (email.lower().strip(),)).fetchone()

def create_or_login(email, password):
    email = (email or "").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise gr.Error("Enter a valid email address / أدخل بريدًا إلكترونيًا صحيحًا.")
    if len(password or "") < 8:
        raise gr.Error("Password must be at least 8 characters / كلمة المرور 8 أحرف على الأقل.")

    row = get_user(email)
    if row:
        candidate = hash_password(password, row["salt"])
        if not hmac.compare_digest(candidate, row["password_hash"]):
            raise gr.Error("Incorrect password / كلمة المرور غير صحيحة.")
        log_event(email, "login")
        return email, "Welcome back / أهلًا بعودتك."

    salt = secrets.token_bytes(16).hex()
    role = "developer" if DEVELOPER_EMAIL and email == DEVELOPER_EMAIL else "user"
    with connect_db() as con:
        con.execute(
            """INSERT INTO users(email,salt,password_hash,role,created_at)
               VALUES(?,?,?,?,?)""",
            (email, salt, hash_password(password, salt), role, now_utc().isoformat())
        )
    log_event(email, "account_created")
    return email, "Account created / تم إنشاء الحساب."

def current_plan(email):
    row = get_user(email)
    if not row:
        return "Not signed in"
    if row["role"] == "developer":
        return "Developer — Unlimited"
    if row["plan"] != "Free" and row["expires_at"]:
        expiry = datetime.fromisoformat(row["expires_at"])
        if expiry > now_utc():
            return f'{row["plan"]} — active until {expiry.astimezone().strftime("%Y-%m-%d %H:%M")}'
    return "Free"

def usage_status(email):
    row = get_user(email)
    if not row:
        return "Please create an account."
    if row["role"] == "developer":
        return "Developer access: unlimited."
    if current_plan(email).startswith(("Daily", "Weekly", "Monthly", "Annual")):
        return current_plan(email)
    y, w, _ = now_utc().isocalendar()
    week_key = f"{y}-W{w:02d}"
    with connect_db() as con:
        rec = con.execute(
            "SELECT count FROM usage WHERE email=? AND week_key=?",
            (email, week_key)
        ).fetchone()
    used = rec["count"] if rec else 0
    return f"Free plan: {used}/{FREE_WEEKLY_LIMIT} generations used this week."

def can_generate(email):
    row = get_user(email)
    if not row:
        return False, "Create an account first."
    if row["role"] == "developer":
        return True, "Developer unlimited."
    plan = current_plan(email)
    if plan.startswith(("Daily", "Weekly", "Monthly", "Annual")):
        return True, plan
    y, w, _ = now_utc().isocalendar()
    week_key = f"{y}-W{w:02d}"
    with connect_db() as con:
        rec = con.execute(
            "SELECT count FROM usage WHERE email=? AND week_key=?",
            (email, week_key)
        ).fetchone()
    used = rec["count"] if rec else 0
    if used >= FREE_WEEKLY_LIMIT:
        return False, "Free limit reached: 3 uses per week. Ask the developer about an upgrade."
    return True, f"{used}/{FREE_WEEKLY_LIMIT} used"

def record_generation(email):
    row = get_user(email)
    if not row or row["role"] == "developer":
        return
    plan = current_plan(email)
    if plan.startswith(("Daily", "Weekly", "Monthly", "Annual")):
        return
    y, w, _ = now_utc().isocalendar()
    week_key = f"{y}-W{w:02d}"
    with connect_db() as con:
        con.execute("""
            INSERT INTO usage(email,week_key,count) VALUES(?,?,1)
            ON CONFLICT(email,week_key) DO UPDATE SET count=count+1
        """, (email, week_key))

def detect_parts(prompt):
    low = (prompt or "").lower()
    found = []
    for name, info in PARTS.items():
        if any(alias in low for alias in info["aliases"]):
            found.append(name)
    return found


def make_arduino_answer(prompt, language):
    if not prompt or not prompt.strip():
        raise gr.Error("Describe your project first.")
    parts = detect_parts(prompt)
    if not parts:
        parts = ["LED"]
        note = ("No known component was confidently detected. The example below is only an LED starter; "
                "edit the component list and pin assignments before wiring.")
    else:
        note = "Review the pin plan against the exact module datasheets before powering the circuit."

    pin_lines = []
    for p in parts:
        pin_lines.append(f"- {p}: {PARTS[p]['pins']}\n  - عربي: {PARTS[p]['pins_ar']}")
    setup = []
    loop = []
    includes = []
    declarations = []

    if "LED" in parts:
        declarations += ["const int ledPin = 8;"]
        setup += ["pinMode(ledPin, OUTPUT);"]
        loop += ["digitalWrite(ledPin, HIGH);", "delay(500);", "digitalWrite(ledPin, LOW);", "delay(500);"]
    if "Push button" in parts:
        declarations += ["const int buttonPin = 2;"]
        setup += ["pinMode(buttonPin, INPUT_PULLUP);"]
        loop += ["if (digitalRead(buttonPin) == LOW) {", "  // Button pressed / الزر مضغوط", "}"]
    if "Servo motor" in parts:
        includes += ["#include <Servo.h>"]
        declarations += ["Servo myServo;"]
        setup += ["myServo.attach(9);"]
        loop += ["myServo.write(0);", "delay(500);", "myServo.write(90);", "delay(500);"]
    if "HC-SR04 ultrasonic" in parts:
        declarations += ["const int trigPin = 3;", "const int echoPin = 4;", "unsigned long durationUs;", "float distanceCm;"]
        setup += ["pinMode(trigPin, OUTPUT);", "pinMode(echoPin, INPUT);", "Serial.begin(9600);"]
        loop += [
            "digitalWrite(trigPin, LOW);", "delayMicroseconds(2);",
            "digitalWrite(trigPin, HIGH);", "delayMicroseconds(10);",
            "digitalWrite(trigPin, LOW);",
            "durationUs = pulseIn(echoPin, HIGH, 30000UL);",
            "distanceCm = durationUs ? (durationUs * 0.0343f / 2.0f) : -1;",
            'Serial.println(distanceCm);', "delay(200);"
        ]
    if "LDR" in parts:
        declarations += ["const int ldrPin = A0;", "int lightValue = 0;"]
        setup += ["Serial.begin(9600);"]
        loop += ["lightValue = analogRead(ldrPin);", 'Serial.println(lightValue);', "delay(200);"]
    if "Buzzer" in parts:
        declarations += ["const int buzzerPin = 6;"]
        setup += ["pinMode(buzzerPin, OUTPUT);"]
        loop += ["tone(buzzerPin, 1000, 150);", "delay(500);"]
    if "Potentiometer" in parts:
        declarations += ["const int potPin = A1;", "int potValue = 0;"]
        setup += ["Serial.begin(9600);"]
        loop += ["potValue = analogRead(potPin);", 'Serial.println(potValue);', "delay(200);"]
    if "DHT11" in parts:
        note += " DHT11 code needs the Adafruit DHT library and exact sensor/module type; this starter only identifies its wiring."
    if "Relay module" in parts or "DC motor driver" in parts:
        note += " Driver/relay output logic is intentionally not generated until the exact module and load requirements are confirmed."

    # Remove duplicate setup lines while preserving order.
    setup = list(dict.fromkeys(setup))
    declarations = list(dict.fromkeys(declarations))
    code_lines = includes + [""] + declarations + ["", "void setup() {"] + ["  " + x for x in setup] + ["}", "", "void loop() {"] + ["  " + x for x in loop] + ["}"]
    code = "\n".join(code_lines)

    parts_text = ", ".join(parts)
    notebook_notes = []
    for part in parts:
        kb_item = HNAI_KNOWLEDGE_BASE.get("components", {}).get(part.upper())
        if kb_item:
            notes = kb_item.get("notes", {})
            notebook_notes.append(
                f"- {kb_item.get('en', part)} / {kb_item.get('ar', part)}: "
                f"{notes.get('en', '')} / {notes.get('ar', '')}"
            )
    notebook_note_text = "\\n".join(notebook_notes)
    explanation = (
        f"Detected components / المكونات المكتشفة: {parts_text}\n\n"
        "How it works / طريقة العمل:\n"
        "- setup() runs once after the board starts.\n"
        "- loop() repeats continuously.\n"
        "- The pin plan maps each component to a suggested Arduino pin.\n\n"
        "Wiring / التوصيل:\n" + "\n".join(pin_lines) +
        "\n\nSafety / ملاحظة: " + note
    )
    return code, explanation

def generate(email, prompt, language):
    allowed, msg = can_generate(email or "")
    if not allowed:
        raise gr.Error(msg)
    code, explanation = make_arduino_answer(prompt, language)
    record_generation(email)
    return code, explanation, usage_status(email)

def explain_code(email, code):
    if not email:
        raise gr.Error("Create an account first.")
    if not code or not code.strip():
        raise gr.Error("Paste Arduino code first.")
    # Local static explanation; no external AI service is called.
    lines = code.splitlines()
    includes = re.findall(r"#include\s*[<\"]([^>\"]+)", code)
    pins = sorted(set(re.findall(r"\b(?:D)?([0-9]{1,2}|A[0-5])\b", code)))
    functions = [name for name in ("setup", "loop", "pinMode", "digitalRead",
                                   "digitalWrite", "analogRead", "analogWrite",
                                   "pulseIn", "tone", "Servo", "attach", "write")
                 if re.search(r"\b" + re.escape(name) + r"\b", code)]
    return (
        f"Static code review / تحليل مبدئي للكود\n"
        f"- Lines / عدد الأسطر: {len(lines)}\n"
        f"- Libraries / المكتبات: {', '.join(includes) if includes else 'No #include found'}\n"
        f"- Pin-like values / أرقام أطراف محتملة: {', '.join(pins) if pins else 'Not detected'}\n"
        f"- Arduino functions / الدوال: {', '.join(functions) if functions else 'Not detected'}\n\n"
        "This is a rule-based explanation, not a full compiler or AI review. "
        "Check board type, libraries, pin conflicts, voltage and current limits before uploading."
    )

def admin_dashboard(email):
    row = get_user(email or "")
    if not row or row["role"] != "developer":
        raise gr.Error("Developer access only.")
    with connect_db() as con:
        users = con.execute(
            "SELECT email,role,plan,expires_at,created_at FROM users ORDER BY created_at DESC"
        ).fetchall()
        events = con.execute(
            "SELECT email,event,created_at FROM events ORDER BY id DESC LIMIT 100"
        ).fetchall()
    user_text = "\n".join(
        f'{u["email"]} | {u["role"]} | {u["plan"]} | expires: {u["expires_at"] or "-"}'
        for u in users
    ) or "No users yet."
    event_text = "\n".join(
        f'{e["created_at"]} | {e["event"]} | {e["email"]}' for e in events
    ) or "No events yet."
    return user_text, event_text

def activate_plan(admin_email, target_email, plan_name):
    row = get_user(admin_email or "")
    if not row or row["role"] != "developer":
        raise gr.Error("Developer access only.")
    target_email = (target_email or "").strip().lower()
    if not get_user(target_email):
        raise gr.Error("That account does not exist yet.")
    if plan_name not in PLANS:
        raise gr.Error("Choose a valid plan.")
    expiry = now_utc() + timedelta(days=PLANS[plan_name]["days"])
    with connect_db() as con:
        con.execute(
            "UPDATE users SET plan=?,expires_at=? WHERE email=?",
            (plan_name, expiry.isoformat(), target_email)
        )
    log_event(target_email, f"plan_activated_{plan_name}_cash")
    return f"Activated {plan_name} for {target_email} until {expiry.strftime('%Y-%m-%d %H:%M UTC')}."

init_db()

with gr.Blocks(title=APP_NAME) as demo:
    session = gr.State("")
    gr.Markdown("# ⚡ H&AI Forge V6\n### MADE WITH HAMZA · Arduino Engineering Workspace")
    gr.Markdown("Create one account to get started. Returning users enter the same email and password.")

    with gr.Tab("Account / الحساب"):
        email = gr.Textbox(label="Email")
        password = gr.Textbox(label="Password (8+ characters)", type="password")
        access_btn = gr.Button("Create account / Continue", variant="primary")
        account_msg = gr.Markdown()
        plan_status = gr.Markdown()
        access_btn.click(create_or_login, [email, password], [session, account_msg]).then(
            lambda e: usage_status(e), [session], [plan_status]
        )

    with gr.Tab("Arduino Builder / منشئ الأكواد"):
        prompt = gr.Textbox(
            label="Describe your project / اشرح مشروعك",
            placeholder="Example: Make an Arduino car with a servo and ultrasonic sensor...",
            lines=4
        )
        language = gr.Radio(["Arabic + English", "Arabic", "English"], value="Arabic + English", label="Language")
        build_btn = gr.Button("Generate code + wiring / توليد الكود والتوصيل", variant="primary")
        code_out = gr.Code(label="Arduino C++", language="cpp")
        explanation_out = gr.Textbox(label="Explanation + wiring / الشرح والتوصيل", lines=16)
        usage_out = gr.Markdown()
        build_btn.click(generate, [session, prompt, language], [code_out, explanation_out, usage_out])

    with gr.Tab("Understand my code / افهم الكود"):
        pasted_code = gr.Code(label="Paste Arduino code here", language="cpp")
        explain_btn = gr.Button("Explain this code / حلّل الكود")
        code_analysis = gr.Textbox(label="Code explanation / شرح الكود", lines=12)
        explain_btn.click(explain_code, [session, pasted_code], [code_analysis])

    with gr.Tab("Arduino Knowledge Library / مكتبة أردوينو"):
        gr.Markdown("### Knowledge imported from your Untitled0.ipynb")
        gr.Markdown("المكتبة الأصلية مدموجة: مكونات الهاردوير، البرمجة، التوقيت، وأدوات فحص الاعتمادية.")
        gr.JSON(value={
            "notebook_hardware": HNAI_KNOWLEDGE_BASE,
            "notebook_programming_and_tools": KNOWLEDGE_LIBRARY,
            "smart_defaults": SMART_DEFAULTS,
            "integrated_component_catalogue": PARTS
        }, label="Integrated H&AI Knowledge Base")

    with gr.Tab("Plans / الباقات"):
        gr.Markdown(
            "| Plan | Price (EGP) | Access |\n"
            "|---|---:|---|\n"
            "| Free | 0 | 3 generations per week |\n"
            "| Daily | 10 | Unlimited while active* |\n"
            "| Weekly | 35 | Unlimited while active* |\n"
            "| Monthly | 99 | Unlimited while active* |\n"
            "| Annual | 799 | Unlimited while active* |\n\n"
            "*Usage remains subject to fair-use and platform limits. Cash payments are activated manually by the developer. "
            "No card payment is collected in this prototype."
        )

    with gr.Tab("Developer panel / لوحة المطور"):
        target = gr.Textbox(label="Customer email to activate")
        chosen_plan = gr.Dropdown(list(PLANS.keys()), value="Monthly", label="Plan")
        activate_btn = gr.Button("Activate after cash received")
        activation_msg = gr.Markdown()
        activate_btn.click(activate_plan, [session, target, chosen_plan], [activation_msg])
        refresh_btn = gr.Button("Refresh users + notifications")
        users_out = gr.Textbox(label="Accounts", lines=10)
        events_out = gr.Textbox(label="Recent signups and logins", lines=12)
        refresh_btn.click(admin_dashboard, [session], [users_out, events_out])

    gr.Markdown(
        "---\n"
        "**Deployment note:** This is a Gradio web app. Deploy `app.py` to a Gradio-compatible host "
        "(for example Hugging Face Spaces) to get a shareable web-app URL. To package it as an Android APK, "
        "a separate Android wrapper/build step is needed."
    )

if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.getenv("PORT", "7860")),
        show_error=True,
        theme=gr.themes.Soft(),
        css=""".gradio-container {background:linear-gradient(135deg,#071321,#15264a 62%,#2b1648)!important} h1,h2,h3 {color:#38bdf8}"""
    )
