# Smart Assistant
 
Smart Assistant is a Windows desktop task manager that accepts plain-language commands. Type what you need in English, Urdu, Hindi or Hinglish, and the app adds, completes or deletes the matching task.
 
## Features
 
- A single command box, with AI interpretation through Google’s Gemini API
- Due dates and times taken from the sentence
- In-app reminders
- Confirmation before deleting one task or all tasks
- Local SQLite storage
- Simple commands that work without the AI service
- Light and dark themes, following the Windows setting
 
## Installation
 
1. Open the [Releases page](https://github.com/xarsalan-sudo/smart-assistant/releases).
2. Download `SmartAssistant-Setup-1.0.0.exe`.
3. Run it, accept the license agreement and follow the steps.
 
The installer is not digitally signed, so Windows may show an “unknown publisher” warning. Continue only if you downloaded the file from the page above.
 
Requirements: Windows 10 or 11 with Microsoft Edge WebView2 Runtime.
 
## Setting up Gemini
 
1. Create an API key in [Google AI Studio](https://aistudio.google.com/apikey).
2. Press `Win + R`, enter `%LOCALAPPDATA%\SmartAssistant` and press Enter. Open the app once first if the folder does not exist.
3. In that folder, create a file named `.env` containing:
 
```
GEMINI_API_KEY=your_key_here
```
 
4. Restart the app.
 
Never share your key or commit it to a repository.
 
## Usage
 
| Purpose | Example |
|---|---|
| Add a task | `buy milk` |
| Add with a time | `call Ali tomorrow 6pm` |
| Complete a task | `milk is done` |
| Delete a task | `delete milk` |
| Delete every task | `delete all tasks` |
 
Without a key or an internet connection, use direct forms such as `add milk`, `done milk`, `delete milk` or `delete all tasks`.
 
## Tips
 
- State `am` or `pm` with times.
- Use distinct task names so the correct task is matched.
- Check important dates after adding them, since AI can make mistakes.
- Keep the app open to receive reminders.
- Do not enter passwords or private information.
 
## Privacy
 
Tasks are stored in `%LOCALAPPDATA%\SmartAssistant`. When Gemini is used, your command, task list and saved phrases are sent to Google. On the free tier, Google may use this data to improve its products. Uninstalling the app does not remove your tasks or key.
 
## Running from source
 
```
git clone https://github.com/xarsalan-sudo/smart-assistant.git
cd smart-assistant
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
 
Optionally, install [Ollama](https://ollama.com) and run `ollama pull gemma3:4b` for a local AI fallback.
 
## Building
 
```
pip install pyinstaller
pyinstaller --noconfirm --windowed --name SmartAssistant --icon icon.ico --add-data "ui;ui" app.py
```
 
Then compile `SmartAssistant.iss` with [Inno Setup](https://jrsoftware.org/isinfo.php).
 
## Project structure
 
| Path | Purpose |
|---|---|
| `app.py` | Desktop window and application logic |
| `brain.py` | Gemini command interpretation |
| `ai.py` | Local rules and Ollama fallback |
| `dates.py` | Date and time parsing |
| `database.py` | SQLite storage |
| `paths.py` | Data folder location |
| `main.py` | Early terminal version |
| `ui/` | Interface (HTML, CSS, JavaScript) |
 
## License and support
 
See [LICENSE.txt](LICENSE.txt). For queries, write to mymsac113@hotmail.com.
 
Developed by Arsalan Ashraf: [GitHub](https://github.com/xarsalan-sudo) | [LinkedIn](https://www.linkedin.com/in/arsalan-ashraf-8aa2b6423/)
 