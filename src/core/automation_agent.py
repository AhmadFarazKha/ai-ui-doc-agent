import google.generativeai as genai
import os
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from PIL import Image
import io
from docx import Document
from docx.shared import Inches
import time
import requests

load_dotenv()

# --- Initialize Gemini API ---
try:
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    if not gemini_api_key:
        raise ValueError("GEMINI_API_KEY not found in .env file.")
    genai.configure(api_key=gemini_api_key)
except Exception:
    gemini_api_key = None 

text_model = genai.GenerativeModel('gemini-1.5-flash')

# --- Helper Function: AI Analysis ---
def _generate_description_with_ai(image_bytes: bytes, context: str) -> str:
    """Generates a technical description for a screenshot using Gemini Vision AI."""
    if not gemini_api_key:
        return "ERROR: Gemini API Key not configured. Cannot generate description."
    
    try:
        # Convert image bytes to PIL Image for multimodal input
        image = Image.open(io.BytesIO(image_bytes))
        prompt = f"""
        You are an expert QA Engineer and Technical Writer.
        Analyze the provided screenshot. Generate a clear, professional description (max 4 sentences) for the documentation.
        
        **Action/Context:** {context}
        
        **Task:**
        1.  Explain the functionality or purpose of the page/element shown.
        2.  Describe key visual components relevant to the context.
        3.  Note any immediate visual feedback (e.g., successful upload, form error).
        
        Provide the description in a structured text format suitable for a report.
        """
        response = text_model.generate_content([prompt, image])
        return response.text
    except Exception as e:
        # Catch token limit or API failure
        return f"AI_FAILURE: Failed to generate description with Gemini. Error: {e}"

# --- Main Automation and Document Generation Function ---
def run_and_document_workflow(url: str, actions: list, output_filename: str, progress_callback=None) -> bytes:
    """
    Automates a sequence of actions, captures screenshots, generates AI descriptions, and compiles a Word document.
    """
    if not gemini_api_key:
        raise Exception("AI Error: Gemini API Key is missing. Check your .env file.")
        
    documentation_data = []
    
    # 1. Initialize Playwright and Browser
    with sync_playwright() as p:
        # Using Chromium as it is generally most compatible
        browser = p.chromium.launch() 
        page = browser.new_page()

        # 2. Initial State and Homepage Capture
        page.goto(url)
        page.wait_for_load_state("networkidle") 
        time.sleep(1) # Give time for JS to load
        
        # Capture Initial State (Homepage)
        homepage_bytes = page.screenshot(full_page=True)
        homepage_desc = _generate_description_with_ai(homepage_bytes, f"Initial state and main visible elements of the URL: {url}.")
        
        documentation_data.append({
            'context': "Homepage / Initial Load",
            'description': homepage_desc,
            'image_bytes': homepage_bytes
        })
        
        progress_callback(1, len(actions) + 1, "Homepage captured and analyzed.")

        # 3. Process Sequence of Actions
        for i, action_step in enumerate(actions):
            action_type, target_selector, input_value = action_step
            context_description = f"Action {i+1}: {action_type} on '{target_selector}' with value '{input_value}'."
            
            try:
                # --- Perform Automation Action ---
                if action_type == 'CLICK':
                    page.locator(target_selector).click()
                elif action_type == 'TYPE':
                    page.locator(target_selector).fill(input_value)
                elif action_type == 'GOTO':
                    page.goto(input_value)
                
                page.wait_for_load_state("networkidle")
                time.sleep(1) # Pause to ensure visual stability for screenshot

                # --- Capture Resulting State ---
                screenshot_bytes = page.screenshot(full_page=True)
                
                # --- AI Analysis ---
                ai_description = _generate_description_with_ai(screenshot_bytes, context_description)
                
                documentation_data.append({
                    'context': f"Step {i+1}: {action_type} Result",
                    'description': ai_description,
                    'image_bytes': screenshot_bytes
                })
                
                progress_callback(i + 2, len(actions) + 1, f"Completed: {action_type} on {target_selector}.")

            except Exception as e:
                # Log action failure but continue if possible
                documentation_data.append({
                    'context': f"Step {i+1}: FAILED Action",
                    'description': f"AUTOMATION FAILED: {action_type} on {target_selector}. Error: {e}",
                    'image_bytes': Image.new('RGB', (800, 400), color = 'red') # Placeholder for failed step
                })
                progress_callback(i + 2, len(actions) + 1, f"FAILED: {action_type} on {target_selector}.")


        browser.close()
    
    # 4. Generate MS Word Document
    doc = Document()
    doc.add_heading('Intelligent Documentation Report', level=1)
    doc.add_paragraph(f"Report Generated for URL: {url}")
    doc.add_paragraph(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    doc.add_paragraph('---')

    for item in documentation_data:
        doc.add_heading(item['context'], level=2)
        doc.add_paragraph(item['description'])
        
        # Prepare image bytes for docx
        image_stream = io.BytesIO(item['image_bytes'])
        
        # Max image width to fit page
        doc.add_picture(image_stream, width=Inches(6.5)) 
        doc.add_paragraph() 

    doc_stream = io.BytesIO()
    doc.save(doc_stream)
    doc_stream.seek(0)
    return doc_stream.getvalue()

# Example: [('TYPE', '#username-input', 'testuser'), ('CLICK', '#login-button', '')]