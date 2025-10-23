# Handwritten Note Recognition System

Convert handwritten notes (English & Math) to digital format using Google Gemini 2.5 Pro.

## Features
- Upload scanned handwritten notes
- Recognizes English text and mathematical expressions
- Formats math content properly
- Download results in TXT, PDF, and original image formats

## Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Set up Google Gemini API:**
   - Copy `.env.example` to `.env`
   - Add your Google API key (same key works for Gemini):
   ```
   GOOGLE_API_KEY=your_api_key_here
   ```

3. **Run the application:**
```bash
python app.py
```

4. **Open browser:**
   Navigate to `http://localhost:5000`

## Usage
1. Click "Choose File" and select a handwritten note image
2. Click "Upload & Process"
3. View the extracted text
4. Download in your preferred format (TXT, PDF, or Image)

## Supported Formats
- Input: JPG, PNG, BMP, GIF
- Output: TXT, PDF, Image

## Notes
- Maximum file size: 16MB
- Best results with clear, high-contrast images
- Math expressions are automatically formatted for readability
