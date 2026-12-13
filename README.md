# 👁️ VisionAI — See Beyond the Image

**An AI-Powered Computer Vision Assistant for Telegram**

VisionAI is an intelligent Telegram bot that combines Computer Vision, Deep Learning, OCR, and Vision-Language Models to help users understand, analyze, and extract information from images.

From detecting objects and extracting text to analyzing screenshots, interpreting charts, and comparing images — VisionAI turns visual content into useful insights.

\<p align="center"> \<img src="assets/banner.png" alt="VisionAI Banner" width="100%"> \</p>

---

## ✨ Features

| Feature                | Description                                                             |
| ---------------------- | ----------------------------------------------------------------------- |
| 🧠 AI Image Analysis   | Describe images, understand scenes, and interpret visual content.       |
| 🎯 Object Detection    | Detect, label, and count objects using YOLO.                            |
| 📝 OCR                 | Extract text from images in English and Persian.                        |
| 🖥️ Screenshot Analysis | Understand screenshots, interfaces, and error messages.                 |
| 📊 Chart Analysis      | Interpret charts, values, trends, and visual patterns.                  |
| 🆚 Image Comparison    | Compare two images and identify similarities and differences.           |
| 🔍 Visual Inspection   | Analyze sharpness, brightness, contrast, noise, and possible anomalies. |
| 💬 Image Q&A           | Ask follow-up questions about previously uploaded images.               |
| 🌐 Bilingual Interface | Supports English and Persian.                                           |
| ⚙️ User Settings       | Customize language, response detail, and analysis preferences.          |

## 🛠️ Technology Stack

- **Python** — Core application
- **Aiogram 3** — Telegram Bot Framework
- **OpenCV** — Image processing and computer vision
- **YOLO / Ultralytics** — Deep-learning object detection
- **Pillow** — Image manipulation
- **Tesseract OCR** — Text recognition
- **EasyOCR** — Alternative OCR engine
- **Vision-Language Models** — AI-powered image understanding
- **SQLite / aiosqlite** — Database and user management
- **Pydantic Settings** — Configuration management
- **Docker** — Containerized deployment

## 🧠 AI Architecture

VisionAI uses a hybrid architecture combining local computer vision models with external Vision-Language Model APIs.

**Vision-Language Models**

Supports OpenAI-compatible API endpoints and Google Gemini, depending on provider configuration.

**Object Detection**

Uses YOLO when the optional Ultralytics dependency is installed. A Vision-Language Model fallback is also available.

**OCR Pipeline**

The automatic OCR mode follows this priority:

1. Tesseract
2. EasyOCR
3. Vision-Language Model fallback

This modular design allows different components to work independently.

## 📂 Project Structure

```text
VisionAI/
│
├── app/
│   ├── database/       # Database and repository layer
│   ├── handlers/       # Telegram message and callback handlers
│   ├── keyboards/      # Interactive Telegram keyboards
│   ├── middlewares/    # Logging, throttling and user context
│   ├── models/         # AI model management
│   ├── services/       # AI services and analysis orchestration
│   ├── utils/          # Utilities, image processing and logging
│   ├── vision/         # Computer vision, OCR and detection
│   └── texts.py        # English and Persian messages
│
├── assets/             # Images and visual assets
├── data/               # SQLite database storage
├── logs/               # Application logs
├── temp/               # Temporary image storage
├── tools/              # Development utilities
│
├── bot.py              # Application entry point
├── config.py           # Application configuration
├── requirements.txt    # Core dependencies
├── requirements-vision.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
└── LICENSE
```

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/visionai-bot.git
cd visionai-bot
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it:

**Windows**

```bash
.venv\Scripts\activate
```

**Linux / macOS**

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

For optional YOLO and EasyOCR support:

```bash
pip install -r requirements-vision.txt
```

### 4. Configure Environment Variables

Create your `.env` file using the example:

```bash
cp .env.example .env
```

On Windows, you can also copy `.env.example` manually and rename the copy to `.env`.

Configure the required settings:

```env
BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN

VISION_PROVIDER=openai
VISION_API_URL=https://api.openai.com/v1
VISION_API_KEY=YOUR_API_KEY
VISION_MODEL=gpt-4o

ADMIN_IDS=

DATABASE_URL=sqlite:///data/visionai.db

MAX_IMAGE_SIZE_MB=20
MAX_IMAGE_DIMENSION=2400

OCR_ENGINE=auto
TESSERACT_LANGS=fas+eng

DEFAULT_LANGUAGE=en
LOG_LEVEL=INFO
```

**Important:** You need a Telegram Bot Token from [@BotFather](https://t.me/BotFather) and a configured Vision API provider for AI-powered image understanding.

The API endpoint and model name depend on your selected provider.

### 5. Install Tesseract OCR

Tesseract is an external system dependency and must be installed separately.

- Windows: [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki)
- Linux: Install the `tesseract-ocr` package and the required language packs.

For Persian and English OCR, configure the appropriate language data files.

### 6. Run VisionAI

```bash
python bot.py
```

Your Telegram bot should now be online.

---

## 🤖 Telegram Commands

| Command     | Description                         |
| ----------- | ----------------------------------- |
| `/start`    | Open the main menu                  |
| `/help`     | Display help and usage instructions |
| `/analyze`  | Analyze an image using AI           |
| `/detect`   | Detect objects in an image          |
| `/ocr`      | Extract text from an image          |
| `/compare`  | Compare two images                  |
| `/settings` | Configure language and preferences  |
| `/cancel`   | Cancel the current operation        |
| `/about`    | Display application information     |

You can also send an image directly and select an analysis tool from the interactive menu.

After an analysis, simply type a question to continue the conversation about the same image.

## 🐳 Docker Deployment

VisionAI includes Docker configuration for containerized deployment.

```bash
docker compose up -d --build
```

Make sure your `.env` file is configured before starting the container.

## 🔐 Privacy & Security

- Images are processed using temporary storage.
- Temporary image files are cleaned up when sessions end.
- User settings and usage information are stored in SQLite.
- API credentials should be stored in environment variables.
- Never commit your `.env` file or expose your bot token and API keys.

**Note:** Images sent to external AI providers may be processed according to those providers' privacy policies. Avoid uploading sensitive images unless you understand the applicable data-handling practices.

## ⚙️ Configuration

VisionAI supports several configurable options:

| Variable                | Purpose                               |
| ----------------------- | ------------------------------------- |
| `VISION_PROVIDER`       | Select the AI provider                |
| `VISION_API_URL`        | Vision API endpoint                   |
| `VISION_API_KEY`        | API authentication key                |
| `VISION_MODEL`          | Vision model name                     |
| `YOLO_MODEL`            | YOLO model configuration              |
| `YOLO_CONFIDENCE`       | Object detection confidence threshold |
| `OCR_ENGINE`            | Select the OCR engine                 |
| `MAX_IMAGE_SIZE_MB`     | Maximum accepted image size           |
| `MAX_IMAGE_DIMENSION`   | Maximum image dimension               |
| `RATE_LIMIT_PER_MINUTE` | Per-user rate limit                   |
| `MAX_DAILY_REQUESTS`    | Daily request limit (0 = unlimited)   |
| `DEFAULT_LANGUAGE`      | Default interface language            |

## 🗺️ Roadmap

- [x] AI-powered image analysis
- [x] Object detection integration
- [x] Persian and English OCR
- [x] Screenshot analysis
- [x] Chart interpretation
- [x] Image comparison
- [x] Visual quality inspection
- [x] Follow-up image conversations
- [x] Docker configuration
- [ ] More computer vision models
- [ ] Advanced batch image processing
- [ ] Extended analytics and reporting

## 🤝 Contributing

Contributions, suggestions, and bug reports are welcome!

1. Fork the repository.
2. Create a feature branch.
3. Commit your changes.
4. Open a Pull Request.

## 📄 License

This project is licensed under the **MIT License**.

See the [LICENSE](LICENSE) file for details.

---

\<p align="center">
&#x20; \<b>VisionAI — See Beyond the Image. 👁️\</b>
&#x20; \<br>
&#x20; Built with Python, Computer Vision and AI.
\</p>
