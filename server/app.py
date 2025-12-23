from flask import Flask, request, jsonify
from flask_cors import CORS
from openpyxl import Workbook, load_workbook
import os
from datetime import datetime
from PIL import Image
import pytesseract
import io
import base64

# Configure Tesseract path for Windows (adjust if needed)
if os.name == 'nt':  # Windows
    tesseract_path = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    if os.path.exists(tesseract_path):
        pytesseract.pytesseract.tesseract_cmd = tesseract_path

app = Flask(__name__)
CORS(app)  # Enable CORS for mobile app

FILE = "bons_commande.xlsx"

# Initialize Excel file if it doesn't exist
if not os.path.exists(FILE):
    wb = Workbook()
    ws = wb.active
    ws.append(["Numero", "Nom", "Info", "Date"])
    wb.save(FILE)

def check_duplicate(numero, nom, info):
    """Check if the entry already exists in Excel"""
    if not os.path.exists(FILE):
        return False
    
    wb = load_workbook(FILE)
    ws = wb.active
    
    # Skip header row, check all data rows
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] == numero and row[1] == nom and row[2] == info:
            return True
    return False

def extract_field(text, keywords):
    """Extract field value from text using keywords"""
    lines = text.split("\n")
    for line in lines:
        for keyword in keywords:
            if keyword.lower() in line.lower():
                # Try different separators
                for sep in [":", "-", "="]:
                    if sep in line:
                        parts = line.split(sep)
                        if len(parts) > 1:
                            return parts[-1].strip()
                # If no separator, try to extract after keyword
                idx = line.lower().find(keyword.lower())
                if idx != -1:
                    return line[idx + len(keyword):].strip()
    return ""

def extract_data_from_text(text):
    """Extract numero, nom, and info from OCR text"""
    numero = extract_field(text, ["bon", "numero", "numéro", "n°", "commande", "ref", "réf"])
    nom = extract_field(text, ["nom", "client", "name", "client:"])
    info = extract_field(text, ["produit", "article", "info", "description", "item", "produits"])
    
    return {
        "numero": numero,
        "nom": nom,
        "info": info
    }

@app.route('/scan', methods=['POST'])
def scan_image():
    """Receive image, perform OCR, and extract data"""
    try:
        data = request.json
        
        if not data or 'image' not in data:
            return jsonify({
                "status": "error",
                "message": "Aucune image fournie"
            }), 400
        
        # Decode base64 image
        image_data = base64.b64decode(data['image'])
        image = Image.open(io.BytesIO(image_data))
        
        # Perform OCR with French and English languages
        try:
            # Try with French language first
            text = pytesseract.image_to_string(image, lang='fra+eng')
        except Exception as lang_error:
            try:
                # Fallback to English only
                text = pytesseract.image_to_string(image, lang='eng')
            except:
                # Final fallback: default language
                text = pytesseract.image_to_string(image)
        
        if not text or not text.strip():
            return jsonify({
                "status": "error",
                "message": "Aucun texte détecté dans l'image"
            }), 400
        
        # Extract data
        extracted_data = extract_data_from_text(text)
        
        return jsonify({
            "status": "ok",
            "text": text,
            "data": extracted_data
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Erreur lors du traitement OCR: {str(e)}"
        }), 500

@app.route('/add', methods=['POST'])
def add_data():
    try:
        data = request.json
        numero = data.get("numero", "").strip()
        nom = data.get("nom", "").strip()
        info = data.get("info", "").strip()
        
        # Validate data
        if not numero and not nom and not info:
            return jsonify({"status": "error", "message": "Données vides"}), 400
        
        # Check for duplicates
        if check_duplicate(numero, nom, info):
            return jsonify({
                "status": "duplicate",
                "message": "Cette entrée existe déjà"
            }), 409
        
        # Add to Excel
        wb = load_workbook(FILE)
        ws = wb.active
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ws.append([numero, nom, info, date_str])
        wb.save(FILE)
        
        return jsonify({
            "status": "ok",
            "message": "Données ajoutées avec succès",
            "data": {
                "numero": numero,
                "nom": nom,
                "info": info,
                "date": date_str
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/get', methods=['GET'])
def get_data():
    """Get all entries from Excel"""
    try:
        if not os.path.exists(FILE):
            return jsonify({"status": "ok", "data": []}), 200
        
        wb = load_workbook(FILE)
        ws = wb.active
        
        entries = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[0] is not None:  # Skip empty rows
                entries.append({
                    "numero": row[0] or "",
                    "nom": row[1] or "",
                    "info": row[2] or "",
                    "date": row[3] or ""
                })
        
        return jsonify({"status": "ok", "data": entries}), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok"}), 200

if __name__ == '__main__':
    print("🚀 Serveur Flask démarré sur http://0.0.0.0:5000")
    print("📊 Fichier Excel: bons_commande.xlsx")
    app.run(host="0.0.0.0", port=5000, debug=True)

