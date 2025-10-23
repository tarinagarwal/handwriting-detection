import os
import io
import re
import requests
import base64
from flask import Flask, render_template, request, send_file, jsonify
from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Get API key from environment
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')

# Using Gemini 2.5 Pro - the most powerful model for handwriting recognition
GEMINI_MODEL = 'gemini-2.5-pro'

def process_image(image_path):
    """Extract text from image using Gemini 2.5 Pro"""
    with open(image_path, 'rb') as image_file:
        image_content = base64.b64encode(image_file.read()).decode('utf-8')
    
    url = f'https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GOOGLE_API_KEY}'
    
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": """Carefully transcribe ALL text from this handwritten image. Include:
- All English text exactly as written
- All mathematical expressions, equations, and formulas
- All numbers, symbols, and special characters
- Preserve line breaks and spacing
- For math: use standard notation (fractions as a/b, exponents as x^2, square root as √, etc.)

Return ONLY the transcribed content, no explanations or commentary."""
                    },
                    {
                        "inline_data": {
                            "mime_type": "image/jpeg",
                            "data": image_content
                        }
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0,
            "maxOutputTokens": 4096
        }
    }
    
    response = requests.post(url, json=payload)
    result = response.json()
    
    if 'error' in result:
        raise Exception(f"API Error: {result['error']['message']}")
    
    if 'candidates' in result and len(result['candidates']) > 0:
        content = result['candidates'][0].get('content', {})
        parts = content.get('parts', [])
        if parts:
            return parts[0].get('text', '').strip()
    
    return ""

def format_math_content(text):
    """Format mathematical expressions for better readability and LaTeX rendering"""
    # Clean up spacing around operators
    text = re.sub(r'(\d+)\s*\+\s*(\d+)', r'\1 + \2', text)
    text = re.sub(r'(\d+)\s*-\s*(\d+)', r'\1 - \2', text)
    text = re.sub(r'(\d+)\s*\*\s*(\d+)', r'\1 × \2', text)
    text = re.sub(r'(\d+)\s*=\s*(\d+)', r'\1 = \2', text)
    
    # Wrap equations in LaTeX delimiters for rendering
    # Detect lines with equations (contains =, +, -, ×, ÷, etc.)
    lines = text.split('\n')
    formatted_lines = []
    
    for line in lines:
        # Check if line contains math operators
        if re.search(r'[=+\-×÷∫∑√^]', line) and not line.strip().startswith('$'):
            # Wrap in inline math delimiters
            formatted_lines.append(f'$ {line.strip()} $')
        else:
            formatted_lines.append(line)
    
    return '\n'.join(formatted_lines)

def create_pdf(text, output_path):
    """Generate PDF from text"""
    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter
    
    c.setFont("Helvetica", 12)
    y_position = height - inch
    
    lines = text.split('\n')
    for line in lines:
        if y_position < inch:
            c.showPage()
            c.setFont("Helvetica", 12)
            y_position = height - inch
        
        c.drawString(inch, y_position, line[:80])  # Limit line length
        y_position -= 15
    
    c.save()

def create_text_image(text, output_path):
    """Generate an image with the extracted text"""
    from PIL import Image, ImageDraw, ImageFont
    
    # Image settings
    img_width = 800
    padding = 40
    line_height = 30
    font_size = 20
    
    # Try to use a better font, fallback to default
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except:
        font = ImageFont.load_default()
    
    # Calculate image height based on text
    lines = text.split('\n')
    img_height = max(400, len(lines) * line_height + padding * 2)
    
    # Create image
    img = Image.new('RGB', (img_width, img_height), color='white')
    draw = ImageDraw.Draw(img)
    
    # Draw text
    y_position = padding
    for line in lines:
        draw.text((padding, y_position), line, fill='black', font=font)
        y_position += line_height
    
    # Save image
    img.save(output_path)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{file.filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        try:
            # Process image
            extracted_text = process_image(filepath)
            
            if not extracted_text:
                return jsonify({'error': 'No text could be extracted from the image'}), 400
            
            formatted_text = format_math_content(extracted_text)
            
            # Save as TXT
            txt_path = filepath.replace(os.path.splitext(filepath)[1], '.txt')
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(formatted_text)
            
            # Save as PDF
            pdf_path = filepath.replace(os.path.splitext(filepath)[1], '.pdf')
            create_pdf(formatted_text, pdf_path)
            
            # Create text image
            img_path = filepath.replace(os.path.splitext(filepath)[1], '_text.png')
            create_text_image(formatted_text, img_path)
            
            return jsonify({
                'success': True,
                'text': formatted_text,
                'files': {
                    'txt': os.path.basename(txt_path),
                    'pdf': os.path.basename(pdf_path),
                    'image': os.path.basename(img_path)
                }
            })
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500

@app.route('/download/<filename>')
def download_file(filename):
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    return send_file(filepath, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
