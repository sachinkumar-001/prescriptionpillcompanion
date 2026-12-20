import os, json, tempfile
from datetime import datetime, timedelta
import gradio as gr
from PIL import Image, ImageOps
from dotenv import load_dotenv
from gtts import gTTS
from google import genai
from google.genai import types

load_dotenv()
LANGUAGES = {'हिन्दी':'hi','English':'en','বাংলা':'bn','தமிழ்':'ta','తెలుగు':'te','मराठी':'mr'}
PROMPT = '''You are an OCR assistant for prescription images, not a clinician. Extract only clearly visible text. Never guess or infer medicine name, strength, dose, frequency, duration or timing. Mark uncertain fields as Needs verification. Return JSON only: {"patient_name":"","doctor_or_clinic":"","date":"","medicines":[{"medicine_name":"","strength":"","dose":"","frequency":"","timing":"","duration":"","uncertain":[]}],"notes":[]}. If unreadable, say so. Do not give medical advice or dosage suggestions.'''
DEMO = {'patient_name':'Demo Patient','doctor_or_clinic':'Sample Family Clinic','date':'20 Dec 2026','medicines':[{'medicine_name':'Medicine A (demo)','strength':'500 mg (demo)','dose':'1 tablet (demo)','frequency':'Twice daily (demo)','timing':'After food (demo)','duration':'5 days (demo)','uncertain':['Fictional demo values; not a real prescription']},{'medicine_name':'Medicine B (demo)','strength':'Needs verification','dose':'Needs verification','frequency':'Needs verification','timing':'Needs verification','duration':'Needs verification','uncertain':['All fields require verification']}],'notes':['Fictional sample data for demonstration only.']}

def format_data(d):
    out=[f"Patient: {d.get('patient_name') or 'Not readable'}",f"Clinic: {d.get('doctor_or_clinic') or 'Not readable'}",f"Date: {d.get('date') or 'Not readable'}"]
    meds=d.get('medicines') or []
    if not meds: out.append('\nNo medicine details could be confidently extracted.')
    for i,m in enumerate(meds,1):
        out.append(f'\nMEDICINE {i}')
        for k,label in [('medicine_name','Name'),('strength','Strength'),('dose','Dose'),('frequency','Frequency'),('timing','Timing'),('duration','Duration')]: out.append(f"{label}: {m.get(k) or 'Needs verification'}")
        if m.get('uncertain'): out.append('Verification flags: '+', '.join(m['uncertain']))
    if d.get('notes'): out.append('\nNotes: '+' | '.join(d['notes']))
    out.append('\nSTATUS: Draft extraction only. Verify every field against the original with a doctor/pharmacist before use.')
    return '\n'.join(out)

def scan(image_path, api_key, demo_mode):
    if demo_mode: return format_data(DEMO), 'Demo mode: fictional data displayed; no image processed.'
    if not image_path: raise gr.Error('Upload a prescription image first.')
    key=(api_key or os.getenv('GEMINI_API_KEY','')).strip()
    if not key: raise gr.Error('Enter a Gemini API key or enable Judge demo mode.')
    try:
        img=ImageOps.exif_transpose(Image.open(image_path)).convert('RGB')
        img.thumbnail((1800,1800))
        client=genai.Client(api_key=key)
        response=client.models.generate_content(model='gemini-2.0-flash',contents=[PROMPT,img],config=types.GenerateContentConfig(response_mime_type='application/json',temperature=0))
        return format_data(json.loads(response.text)), 'Extraction complete. Check every field; do not use uncertain details.'
    except Exception as e: raise gr.Error(f'Could not process image: {e}')

def voice(text, language):
    if not text or not text.strip(): raise gr.Error('Enter instructions verified by a healthcare professional.')
    f=tempfile.NamedTemporaryFile(delete=False,suffix='.mp3'); f.close()
    try: gTTS(text=text.strip(),lang=LANGUAGES[language],slow=True).save(f.name); return f.name
    except Exception as e: raise gr.Error(f'Voice generation failed: {e}')

def reminders(medicine,note,first,interval,days):
    if not medicine.strip() or not note.strip(): raise gr.Error('Enter medicine label and verified reminder note.')
    try: start=datetime.strptime(first.strip(),'%Y-%m-%d %H:%M'); interval=int(interval); days=int(days)
    except: raise gr.Error('Use YYYY-MM-DD HH:MM and valid schedule values.')
    if not 1<=interval<=24 or not 1<=days<=30: raise gr.Error('Interval: 1–24 hours; duration: 1–30 days.')
    events=[]; n=0
    while start+timedelta(hours=n*interval)<start+timedelta(days=days):
        dt=start+timedelta(hours=n*interval); desc=note.replace('\\','\\\\').replace('\n','\\n').replace(',','\\,').replace(';','\\;')
        events += ['BEGIN:VEVENT',f'UID:pillcare-{n}-{dt:%Y%m%dT%H%M%S}@prototype',f'DTSTAMP:{datetime.utcnow():%Y%m%dT%H%M%SZ}',f'DTSTART:{dt:%Y%m%dT%H%M%S}',f'DTEND:{dt+timedelta(minutes=5):%Y%m%dT%H%M%S}',f'SUMMARY:Medicine reminder - {medicine.strip()}',f'DESCRIPTION:{desc}','BEGIN:VALARM','TRIGGER:PT0M','ACTION:DISPLAY',f'DESCRIPTION:Medicine reminder - {medicine.strip()}','END:VALARM','END:VEVENT']; n+=1
    f=tempfile.NamedTemporaryFile(delete=False,suffix='.ics',mode='w',encoding='utf-8'); f.write('BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//PillCare//EN\n'+'\n'.join(events)+'\nEND:VCALENDAR\n'); f.close()
    return f.name,f'Created {n} calendar reminders. Import the file into your calendar app.'

CSS='.gradio-container{max-width:1120px!important;margin:auto!important}.hero{padding:26px 28px;border-radius:20px;background:linear-gradient(120deg,#123b3a,#176b62);color:white;margin-bottom:16px}.hero h1{font-size:34px!important;margin-bottom:5px!important}.hero p{font-size:15px;opacity:.92}'
with gr.Blocks(title='PillCare | Prescription & Pill Companion',theme=gr.themes.Soft(),css=CSS) as demo:
    gr.HTML('<div class="hero"><h1>💊 PillCare</h1><p>Prescription understanding and medication reminders — designed with older adults in mind.</p><b>SCAN · VERIFY · LISTEN · REMEMBER</b></div>')
    gr.Markdown('### A calmer, clearer way to manage medicine\nUpload a prescription, review extracted text, listen to verified instructions, and create reminders from a schedule confirmed by a healthcare professional.')
    with gr.Row():
        demo_mode=gr.Checkbox(value=True,label='Judge demo mode (fictional sample data; no API key required)')
        api_key=gr.Textbox(label='Gemini API key (only for live scanning)',type='password')
    with gr.Row():
        with gr.Column():
            gr.Markdown('#### 01 · Scan prescription')
            image=gr.Image(type='filepath',label='Prescription / medicine strip image',height=260)
            scan_btn=gr.Button('✦ Read prescription',variant='primary',size='lg')
        with gr.Column():
            gr.Markdown('#### 02 · Review extracted details')
            result=gr.Textbox(label='AI transcription',lines=15,placeholder='Extracted details appear here.')
            status=gr.Markdown('**Waiting for scan or demo selection.**')
    scan_btn.click(scan,[image,api_key,demo_mode],[result,status])
    gr.Markdown('---')
    with gr.Row():
        with gr.Column():
            gr.Markdown('#### 03 · Listen in your language')
            lang=gr.Dropdown(list(LANGUAGES),value='हिन्दी',label='Preferred language')
            spoken=gr.Textbox(label='Verified instructions for narration',lines=4,placeholder='Enter only instructions confirmed by a doctor/pharmacist.')
            voice_btn=gr.Button('🔊 Generate slow voice',variant='primary')
            audio=gr.Audio(label='Voice playback',type='filepath')
            voice_btn.click(voice,[spoken,lang],audio)
        with gr.Column():
            gr.Markdown('#### 04 · Set a reminder')
            gr.Markdown('Use a schedule already confirmed by a healthcare professional. PillCare does not decide dose or frequency.')
            med=gr.Textbox(label='Medicine label'); note=gr.Textbox(label='Verified reminder note',lines=2)
            first=gr.Textbox(label='First reminder · YYYY-MM-DD HH:MM',placeholder='2026-12-21 08:00')
            interval=gr.Dropdown([4,6,8,12,24],value=12,label='Prescribed interval (hours)')
            days=gr.Dropdown([1,3,5,7,14,30],value=7,label='Reminder duration (days)')
            rem_btn=gr.Button('Create calendar reminders',variant='primary'); cal=gr.File(label='Calendar file (.ics)'); rem_status=gr.Markdown()
            rem_btn.click(reminders,[med,note,first,interval,days],[cal,rem_status])
    gr.Markdown('---\n**Safety built in:** AI transcribes visible text only; uncertain details require human verification; reminders use user-entered verified schedules. This is an educational prototype, not a medical device or a source of medical advice.')
if __name__=='__main__': demo.launch()
