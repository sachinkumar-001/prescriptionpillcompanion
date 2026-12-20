# PillCare — Judge-ready prototype

## Demo features
- Prescription/medicine-strip image upload and Gemini Flash extraction.
- Explicit uncertain-field flags and human verification step.
- Slow text-to-speech in Hindi, English, Bengali, Tamil, Telugu and Marathi.
- Calendar reminder export as an `.ics` file using a user-entered, professionally verified schedule.
- Judge demo mode with fictional sample data; works without an API key for a predictable presentation.

## Run locally
Requires Python 3.10+.

```bash
python -m venv .venv
```
Windows PowerShell:
```powershell
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
macOS/Linux:
```bash
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open the local Gradio URL shown in the terminal (normally http://127.0.0.1:7860).

## Demo for judges
1. Keep **Judge demo mode** enabled.
2. Click **Read prescription** to display clearly labelled fictional sample data.
3. Enter verified demo narration text and generate Hindi voice.
4. Enter a sample medicine label, verified note and demo schedule; export the calendar file.
5. Explain that live prescription scanning is enabled by turning off demo mode and entering a Gemini API key.

## Live AI scan
Turn off demo mode and enter a Gemini API key, or set `GEMINI_API_KEY` in the environment. Upload a clear image and click Read prescription.

## Safety and limitations
Educational prototype only; not a medical device. AI may misread handwriting or packaging. Never use extracted dose, frequency, timing or duration until checked against the original and confirmed by a doctor/pharmacist or responsible caregiver. No dosage calculation, treatment recommendation or drug-interaction checking is performed. Gemini and gTTS require internet. Calendar notifications depend on the calendar app after importing the `.ics` file.
