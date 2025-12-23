import streamlit as st
import requests
import pandas as pd
from datetime import datetime
import time
import os
from PIL import Image
import io
from openpyxl import Workbook, load_workbook
import base64
import re
import numpy as np

# Try to import EasyOCR (better OCR)
try:
    import easyocr
    OCR_READER = easyocr.Reader(['fr', 'en'], gpu=False)  # Français et Anglais
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    OCR_READER = None
    st.warning("⚠️ EasyOCR n'est pas installé. Installez-le avec : `pip install easyocr`")

# Try to import pdf2image
try:
    from pdf2image import convert_from_bytes
    PDF_SUPPORT = True
    
    # Try to configure poppler path if not in PATH
    poppler_paths = [
        r"C:\poppler-windows-25.12.0-0\Library\bin",
        r"C:\poppler-windows-25.12.0-0\bin",
        r"C:\poppler-windows-25.12.0-0",
        r"C:\poppler\Library\bin",
        r"C:\poppler\bin",
        r"C:\poppler",
    ]
    
    # Try to find poppler recursively
    poppler_found = False
    for path in poppler_paths:
        if os.path.exists(os.path.join(path, "pdftoppm.exe")):
            os.environ["PATH"] = path + os.pathsep + os.environ.get("PATH", "")
            poppler_found = True
            break
    
    # If not found, search recursively
    if not poppler_found:
        import glob
        for base_path in [r"C:\poppler-windows-25.12.0-0", r"C:\poppler"]:
            if os.path.exists(base_path):
                found_files = glob.glob(os.path.join(base_path, "**", "pdftoppm.exe"), recursive=True)
                if found_files:
                    bin_path = os.path.dirname(found_files[0])
                    os.environ["PATH"] = bin_path + os.pathsep + os.environ.get("PATH", "")
                    poppler_found = True
                    break
    
except ImportError:
    PDF_SUPPORT = False

# EasyOCR est maintenant utilisé à la place de Tesseract

st.set_page_config(
    page_title="📊 Gestion des Bons de Commande",
    page_icon="📊",
    layout="wide"
)

SERVER_URL = "http://localhost:5000"

# Initialize session state
if 'last_update' not in st.session_state:
    st.session_state.last_update = None
if 'last_added' not in st.session_state:
    st.session_state.last_added = None
if 'excel_file' not in st.session_state:
    st.session_state.excel_file = "bons_commande.xlsx"

st.title("📊 Gestion des Bons de Commande")
st.markdown("---")

# Excel file selection
st.sidebar.header("⚙️ Configuration")
excel_option = st.sidebar.radio(
    "Fichier Excel :",
    ["Utiliser fichier existant", "Créer nouveau fichier"]
)

if excel_option == "Utiliser fichier existant":
    excel_files = [f for f in os.listdir(".") if f.endswith(".xlsx")]
    if excel_files:
        selected_file = st.sidebar.selectbox("Sélectionner le fichier Excel", excel_files)
        st.session_state.excel_file = selected_file
    else:
        st.sidebar.warning("Aucun fichier Excel trouvé. Création automatique.")
        st.session_state.excel_file = "bons_commande.xlsx"
else:
    new_file_name = st.sidebar.text_input("Nom du nouveau fichier", "bons_commande.xlsx")
    if not new_file_name.endswith(".xlsx"):
        new_file_name += ".xlsx"
    st.session_state.excel_file = new_file_name

# Initialize Excel file if it doesn't exist
if not os.path.exists(st.session_state.excel_file):
    wb = Workbook()
    ws = wb.active
    ws.append(["Numero", "Nom", "Info", "Date", "Fichier source"])
    wb.save(st.session_state.excel_file)
    st.sidebar.success(f"✅ Fichier créé : {st.session_state.excel_file}")

st.sidebar.info(f"📄 Fichier actuel : **{st.session_state.excel_file}**")

# Status indicator
col1, col2 = st.columns([3, 1])
with col2:
    try:
        response = requests.get(f"{SERVER_URL}/health", timeout=2)
        if response.status_code == 200:
            st.success("🟢 Serveur connecté")
        else:
            st.error("🔴 Serveur erreur")
    except:
        st.warning("⚠️ Serveur non connecté (optionnel pour cette fonctionnalité)")

st.markdown("---")

# File upload section
st.header("📤 Traitement de Bons de Commande (PDF/PNG)")

# Always allow PDF in file uploader
file_types = ['pdf', 'png', 'jpg', 'jpeg']

uploaded_files = st.file_uploader(
    "Sélectionnez un ou plusieurs fichiers (PDF, PNG, JPG, JPEG)",
    type=file_types,
    accept_multiple_files=True
)

if not OCR_AVAILABLE:
    st.error("⚠️ **ERREUR** : EasyOCR n'est pas installé. Installez-le avec : `pip install easyocr`")
    st.info("💡 EasyOCR est un OCR beaucoup plus performant que Tesseract pour le français et l'anglais.")
elif not PDF_SUPPORT:
    st.warning("⚠️ **Attention** : Le support PDF n'est pas disponible. Pour traiter les fichiers PDF, installez `pdf2image` et Poppler. Les fichiers PNG/JPG fonctionnent normalement.")

def check_duplicate_in_excel(excel_file, numero, nom, info):
    """Check if entry exists in Excel"""
    if not os.path.exists(excel_file):
        return False
    try:
        wb = load_workbook(excel_file)
        ws = wb.active
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[0] == numero and row[1] == nom and row[2] == info:
                return True
    except:
        pass
    return False

def extract_field(text, keywords):
    """Extract field value from text using keywords - improved version with better regex"""
    lines = text.split("\n")
    
    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            continue
            
        for keyword in keywords:
            # Check if keyword is in the line (case insensitive)
            if keyword.lower() in line_clean.lower():
                # Try different separators with regex
                import re
                # Pattern: keyword followed by optional separators and then value
                patterns = [
                    rf'{re.escape(keyword)}\s*[:\-=]\s*(.+)',  # keyword: value
                    rf'{re.escape(keyword)}\s+(\w.+)',  # keyword value
                    rf'{re.escape(keyword)}\s*\((.+?)\)',  # keyword (value)
                ]
                
                for pattern in patterns:
                    match = re.search(pattern, line_clean, re.IGNORECASE)
                    if match:
                        value = match.group(1).strip()
                        # Clean up value
                        value = re.sub(r'^[:\-\s]+', '', value)  # Remove leading separators
                        value = re.sub(r'[:\-\s]+$', '', value)  # Remove trailing separators
                        if value and len(value) > 0:
                            return value
                
                # If no regex match, try simple split
                for sep in [":", "-", "="]:
                    if sep in line_clean:
                        parts = line_clean.split(sep, 1)
                        if len(parts) > 1:
                            value = parts[-1].strip()
                            if value:
                                return value
    
    return ""

def extract_data_from_text(text):
    """Extract numero, nom, and info from OCR text - MUCH IMPROVED extraction"""
    import re
    
    numero = ""
    nom = ""
    info = ""
    
    # Clean text: replace multiple spaces/newlines with single ones
    text_clean = re.sub(r'\s+', ' ', text)
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    
    # ========== EXTRACT NUMERO (ID de commande) ==========
    # Method 1: Try keywords first (including "Order ID" pattern)
    numero_keywords = [
        "bon", "numero", "numéro", "n°", "n:", "commande", "ref", "réf", "référence",
        "reference", "order", "commande n", "bon n", "bc", "bc n", "po", "purchase order",
        "order id", "orderid", "id", "identifiant", "no", "n°", "n° commande", "commande n°", "bon de commande n°"
    ]
    numero = extract_field(text, numero_keywords)
    
    # Method 2: Special handling for "Order ID" pattern in tables
    if not numero:
        # Look for "Order ID" followed by a number (table format)
        order_id_patterns = [
            r'order\s+id\s*[:\|]?\s*(\d{4,})',  # Order ID: 10251 or Order ID | 10251
            r'order\s+id\s+(\d{4,})',  # Order ID 10251
            r'\border\s+id\b.*?(\d{4,})',  # Order ID ... 10251 (flexible spacing)
        ]
        for pattern in order_id_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                numero = match.group(1)
                break
    
    # Method 3: Regex patterns for common numero formats
    if not numero:
        numero_patterns = [
            r'\b(?:bon|bc|po|commande|ref|réf|référence|order)\s*[:\-]?\s*[n°#]?\s*(\d{3,})',  # BC: 12345, Bon n°1234
            r'\b(?:BC|PO|BO|BCN|CMD)[\s\-_]?(\d{4,})',  # BC-2024-001, PO12345
            r'(?:n°|#|numéro|numero)\s*[:\-]?\s*(\d{4,})',  # n° 10252, #12345
            r'\b(\d{5,})\b',  # Standalone 5+ digit numbers (common for order IDs like 10251)
            r'commande[\s:]?\s*(\d{4,})',  # commande: 12345
        ]
        
        for pattern in numero_patterns:
            matches = re.findall(pattern, text_clean, re.IGNORECASE)
            if matches:
                # Take the first match that looks like a valid order number
                for match in matches:
                    if len(str(match)) >= 4:  # At least 4 digits
                        numero = str(match)
                        break
                if numero:
                    break
    
    # Method 4: Extract from filename-like patterns in text
    if not numero:
        # Look for patterns like "purchase_orders_10251" or "BC_12345"
        filename_pattern = r'(?:order|commande|bon|bc|po)[_\s-]+(\d{4,})'
        match = re.search(filename_pattern, text_clean, re.IGNORECASE)
        if match:
            numero = match.group(1)
    
    # ========== EXTRACT NOM (Fournisseur/Client) ==========
    # Method 1: Try keywords (including "Customer Name" pattern)
    nom_keywords = [
        "fournisseur", "supplier", "client", "customer", "nom", "name", "nom client",
        "client name", "customer name", "nom fournisseur", "company", "entreprise", "société", "raison sociale",
        "adresse", "address", "livraison", "delivery", "facturation", "billing"
    ]
    nom = extract_field(text, nom_keywords)
    
    # Method 2: Special handling for "Customer Name" in tables
    if not nom:
        # Look for "Customer Name" followed by a name (table format)
        customer_name_patterns = [
            r'customer\s+name\s*[:\|]?\s*([A-Z][a-zA-Z\s]{2,50})',  # Customer Name: Mary Saveley
            r'customer\s+name\s+([A-Z][a-zA-Z\s]{2,50})',  # Customer Name Mary Saveley
            r'\bcustomer\s+name\b.*?([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)',  # Customer Name ... Mary Saveley
        ]
        for pattern in customer_name_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                potential_nom = match.group(1).strip()
                # Clean up: remove common table separators
                potential_nom = re.sub(r'[|\|]', '', potential_nom).strip()
                if len(potential_nom) > 2 and len(potential_nom) < 100:
                    nom = potential_nom
                    break
    
    # Method 3: Find company/firm names (capitalized words, usually in header)
    if not nom:
        # Look in first 30 lines for capitalized company names
        header_lines = lines[:30]
        for line in header_lines:
            line_clean = line.strip()
            # Skip lines that look like addresses or contain order IDs (5+ digits)
            if re.search(r'\d{5,}', line_clean):  # Skip if has long numbers (like order IDs)
                continue
            if re.search(r'\b(order\s+id|customer\s+name|product)\b', line_clean, re.IGNORECASE):  # Skip table headers
                continue
            
            # Look for lines with capitalized words (person or company names)
            words = line_clean.split()
            if len(words) >= 1 and len(words) <= 6:
                # Check if most words start with uppercase (like "Mary Saveley")
                caps_count = sum(1 for w in words if w and (w[0].isupper() or w[0].isalpha()))
                if caps_count >= len(words) * 0.7:  # 70% capitalized
                    potential_nom = " ".join(words)
                    # Exclude common headers and table-related words
                    exclude_words = ["bon", "commande", "purchase", "order", "numero", "numéro", "id", "products", "quantity", "price"]
                    if not any(ex in potential_nom.lower() for ex in exclude_words):
                        if len(potential_nom) > 3 and len(potential_nom) < 100:
                            nom = potential_nom
                            break
    
    # Method 4: Look for lines after "Fournisseur:" or "Client:" that might have been missed
    if not nom:
        for i, line in enumerate(lines[:20]):
            if re.search(r'\b(fournisseur|client|customer|supplier)\s*[:\|]', line, re.IGNORECASE):
                # Try to extract from the same line after the colon
                parts = re.split(r'[:\|]', line, 1)
                if len(parts) > 1:
                    potential_nom = parts[1].strip()
                    # Clean up
                    potential_nom = re.sub(r'[|\|]', '', potential_nom).strip()
                    words = potential_nom.split()[:3]  # Take first few words
                    potential_nom = " ".join(words)
                    if len(potential_nom) > 2 and len(potential_nom) < 100:
                        nom = potential_nom
                        break
                # Or check next line
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if len(next_line) > 2 and len(next_line) < 100 and not re.search(r'\d{4,}', next_line):
                        nom = next_line
                        break
    
    # ========== EXTRACT INFO (Produits/Articles) ==========
    # Method 1: Try keywords
    info_keywords = [
        "produit", "article", "item", "produits", "articles", "items",
        "designation", "désignation", "product", "products", "description",
        "description produit", "libellé", "libelle"
    ]
    info = extract_field(text, info_keywords)
    
    # Method 2: Extract product list from tables (after "Products" section)
    if not info:
        product_lines = []
        products_section_found = False
        
        for i, line in enumerate(lines):
            line_lower = line.lower()
            # Detect start of products section
            if re.search(r'\b(products?|produits?)\b', line_lower) and not products_section_found:
                products_section_found = True
                continue
            
            # After finding products section, extract product names
            if products_section_found:
                # Skip table headers (Product ID, Product, Quantity, Unit Price, etc.)
                if re.search(r'\b(product\s+id|product\s*:|quantity|unit\s+price|price)\b', line_lower):
                    continue
                # Skip totals and footers
                if any(x in line_lower for x in ["total", "somme", "montant", "tva", "page", "---"]):
                    break
                
                # Look for product lines (usually have product names)
                words = line.split()
                if len(words) > 0:
                    # Skip lines that are just numbers or dates
                    if re.match(r'^[\d\s\-\.]+$', line.strip()):
                        continue
                    
                    # Extract product name (usually first meaningful text after numbers)
                    # Format might be: "22 Gustaf's Knäckebröd 6 16.8"
                    # We want: "Gustaf's Knäckebröd"
                    
                    # Try to find product name (skip leading numbers/dates)
                    product_words = []
                    found_text_start = False
                    for word in words:
                        # Skip if it's just a number (ID or quantity or price)
                        if re.match(r'^[\d\.]+$', word):
                            continue
                        # If we find text, start collecting
                        if word and any(c.isalpha() for c in word):
                            found_text_start = True
                            product_words.append(word)
                        elif found_text_start:
                            # Continue collecting until we hit another number (likely quantity/price)
                            if re.match(r'^\d+\.?\d*$', word):
                                break
                            product_words.append(word)
                    
                    if product_words:
                        product_name = " ".join(product_words[:4])  # Take up to 4 words
                        if len(product_name) > 3:
                            product_lines.append(product_name)
                            if len(product_lines) >= 5:  # Collect up to 5 products
                                break
        
        if product_lines:
            info = " | ".join(product_lines)
    
    # Method 3: Extract product list (fallback - lines with both text and numbers)
    if not info:
        product_lines = []
        for line in lines[5:min(40, len(lines))]:  # Skip first 5 lines, check more lines
            line_clean = line.strip()
            # Skip if looks like header/footer
            if any(x in line_clean.lower() for x in ["total", "somme", "montant", "tva", "page", "---", "order id", "customer"]):
                continue
            # Skip table headers
            if re.search(r'\b(product\s+id|quantity|unit\s+price)\b', line_clean.lower()):
                continue
            # Look for lines with product-like content (has numbers and text)
            if re.search(r'\d+', line_clean) and len(line_clean.split()) > 2:
                # Extract meaningful text (skip leading numbers)
                words = line_clean.split()
                text_words = [w for w in words if any(c.isalpha() for c in w)][:4]  # First 4 text words
                if text_words:
                    product_line = " ".join(text_words)
                    if len(product_line) > 5:
                        product_lines.append(product_line)
                        if len(product_lines) >= 3:  # Collect up to 3 products
                            break
        
        if product_lines:
            info = " | ".join(product_lines)
    
    # Method 3: Fallback - extract meaningful text snippet
    if not info and len(text_clean) > 100:
        # Take middle section (avoid headers/footers)
        words = text_clean.split()
        if len(words) > 20:
            # Take words from middle section
            start_idx = len(words) // 4
            end_idx = start_idx + 15
            info = " ".join(words[start_idx:end_idx])[:150]
    
    # Clean extracted values
    numero = numero.strip() if numero else ""
    nom = nom.strip() if nom else ""
    info = info.strip() if info else ""
    
    # Limit lengths
    numero = numero[:50] if len(numero) > 50 else numero
    nom = nom[:100] if len(nom) > 100 else nom
    info = info[:500] if len(info) > 500 else info
    
    return {
        "numero": numero,
        "nom": nom,
        "info": info
    }

def process_image(image, filename):
    """Process a single image and return extracted data using EasyOCR (much better than Tesseract)"""
    try:
        if not OCR_AVAILABLE or OCR_READER is None:
            return None, "EasyOCR n'est pas disponible. Installez-le avec: pip install easyocr"
        
        # Convert PIL image to numpy array
        img_array = np.array(image)
        
        # Perform OCR with EasyOCR (much better accuracy than Tesseract)
        results = OCR_READER.readtext(img_array)
        
        # Combine all detected text with confidence filtering and better formatting
        text_parts = []
        prev_y = None
        current_line = []
        
        # Sort by y-coordinate (top to bottom) to maintain reading order
        sorted_results = sorted(results, key=lambda x: (x[0][0][1] + x[0][2][1]) / 2)  # Average y coordinate
        
        for (bbox, text, confidence) in sorted_results:
            if confidence > 0.3:  # Filter low confidence results
                current_y = (bbox[0][1] + bbox[2][1]) / 2  # Average y coordinate
                
                # Group text on similar horizontal lines
                if prev_y is not None and abs(current_y - prev_y) > 30:  # New line (threshold: 30 pixels)
                    if current_line:
                        text_parts.append(" ".join(current_line))
                        current_line = []
                
                current_line.append(text.strip())
                prev_y = current_y
        
        # Add last line
        if current_line:
            text_parts.append(" ".join(current_line))
        
        text = "\n".join(text_parts)
        
        if not text or not text.strip():
            return None, "Aucun texte détecté"
        
        # Extract data
        extracted = extract_data_from_text(text)
        
        # Debug: show extracted data
        if not extracted.get("numero") and not extracted.get("nom") and not extracted.get("info"):
            # If nothing extracted, return the first 200 chars of text as info
            extracted["info"] = text[:200].replace("\n", " ").strip()
        
        return extracted, text
    except Exception as e:
        return None, f"Erreur OCR: {str(e)}"

def process_pdf(pdf_bytes, filename):
    """Process PDF and return list of extracted data"""
    results = []
    if not PDF_SUPPORT:
        return results
    
    try:
        # Verify PDF is not empty
        if not pdf_bytes or len(pdf_bytes) == 0:
            return results
        
        # Convert PDF to images with error handling
        try:
            images = convert_from_bytes(pdf_bytes, dpi=200, first_page=None, last_page=None)
        except Exception as pdf_error:
            error_msg = str(pdf_error).lower()
            if "poppler" in error_msg or "pdftoppm" in error_msg:
                raise Exception(f"Poppler n'est pas installé ou pas dans le PATH")
            elif "empty" in error_msg or "syntax error" in error_msg:
                raise Exception(f"Le PDF semble être corrompu ou vide")
            else:
                raise Exception(f"Erreur lors de la conversion du PDF: {str(pdf_error)}")
        
        if not images or len(images) == 0:
            return results
        
        # Process each page
        for i, image in enumerate(images):
            try:
                extracted, text = process_image(image, f"{filename}_page_{i+1}")
                if extracted:
                    results.append({
                        "data": extracted,
                        "text": text,
                        "page": i + 1
                    })
            except Exception as page_error:
                # Continue with next page if one fails
                continue
                
    except Exception as e:
        error_msg = str(e)
        # The error will be caught and displayed in the main loop
        raise e
    
    return results

if uploaded_files:
    if st.button("🚀 Traiter les fichiers", type="primary"):
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        total_files = len(uploaded_files)
        processed_count = 0
        added_count = 0
        skipped_count = 0
        errors = []
        added_entries = []  # Liste des entrées ajoutées pour affichage
        
        # Load or create Excel file
        if os.path.exists(st.session_state.excel_file):
            wb = load_workbook(st.session_state.excel_file)
            ws = wb.active
            
            # Check if headers exist
            if ws.max_row == 0 or ws.cell(1, 1).value != "Numero":
                ws.append(["Numero", "Nom", "Info", "Date", "Fichier source"])
        else:
            wb = Workbook()
            ws = wb.active
            ws.append(["Numero", "Nom", "Info", "Date", "Fichier source"])
        
        for idx, uploaded_file in enumerate(uploaded_files):
            status_text.text(f"Traitement de {uploaded_file.name} ({idx + 1}/{total_files})...")
            
            try:
                file_bytes = uploaded_file.read()
                filename = uploaded_file.name
                
                results = []
                
                # Check file type
                if filename.lower().endswith('.pdf'):
                    # Process PDF
                    if not PDF_SUPPORT:
                        errors.append(f"{filename}: Support PDF non disponible. Installez pdf2image et Poppler.")
                        continue
                    
                    try:
                        results = process_pdf(file_bytes, filename)
                        if not results:
                            errors.append(f"{filename}: ❌ OCR a échoué - Aucun texte détecté dans le PDF ou PDF corrompu")
                    except Exception as pdf_err:
                        error_msg = str(pdf_err)
                        if "poppler" in error_msg.lower():
                            errors.append(f"{filename}: ❌ Poppler n'est pas installé. Installez Poppler pour traiter les PDF.")
                        elif "corrompu" in error_msg.lower() or "empty" in error_msg.lower():
                            errors.append(f"{filename}: ❌ PDF corrompu ou vide - Impossible de convertir en image")
                        else:
                            errors.append(f"{filename}: ❌ Erreur PDF: {error_msg}")
                elif filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    # Process image
                    try:
                        image = Image.open(io.BytesIO(file_bytes))
                        extracted, text = process_image(image, filename)
                        if extracted:
                            results.append({
                                "data": extracted,
                                "text": text,
                                "page": 1
                            })
                        else:
                            errors.append(f"{filename}: ❌ OCR a échoué - Aucun texte détecté dans l'image")
                    except Exception as e:
                        errors.append(f"{filename}: ❌ Erreur lors du traitement de l'image: {str(e)}")
                
                # Add to Excel
                if results:
                    # Process results from OCR
                    for result in results:
                        data = result["data"]
                        numero = data.get("numero", "").strip()
                        nom = data.get("nom", "").strip()
                        info = data.get("info", "").strip()
                        
                        # If no data extracted, use filename as numero
                        if not numero and not nom and not info:
                            # Try to extract number from filename
                            filename_match = re.search(r'(\d+)', filename)
                            if filename_match:
                                numero = filename_match.group(1)
                            else:
                                numero = filename.replace(".pdf", "").replace(".png", "").replace(".jpg", "").replace(".jpeg", "")
                            info = f"Texte OCR disponible (voir aperçu)" if result.get("text") else "Aucune donnée extraite"
                        
                        # Check for duplicates
                        if not check_duplicate_in_excel(st.session_state.excel_file, numero, nom, info):
                            date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            source_file = f"{filename}" + (f" (page {result['page']})" if result.get('page', 1) > 1 else "")
                            ws.append([numero, nom, info, date_str, source_file])
                            added_count += 1
                            # Ajouter à la liste des entrées ajoutées
                            added_entries.append({
                                "fichier": filename,
                                "numero": numero if numero else "(vide)",
                                "nom": nom if nom else "(vide)",
                                "info": info[:50] + "..." if info and len(info) > 50 else (info if info else "(vide)")
                            })
                        else:
                            skipped_count += 1
                else:
                    # No OCR results, but still add entry with filename number
                    filename_match = re.search(r'(\d+)', filename)
                    if filename_match:
                        numero = filename_match.group(1)
                    else:
                        numero = filename.replace(".pdf", "").replace(".png", "").replace(".jpg", "").replace(".jpeg", "")
                    nom = ""
                    info = "OCR n'a pas pu extraire de texte"
                    
                    if not check_duplicate_in_excel(st.session_state.excel_file, numero, nom, info):
                        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        ws.append([numero, nom, info, date_str, filename])
                        added_count += 1
                        # Ajouter à la liste des entrées ajoutées
                        added_entries.append({
                            "fichier": filename,
                            "numero": numero if numero else "(vide)",
                            "nom": nom if nom else "(vide)",
                            "info": info if info else "OCR échoué"
                        })
                    else:
                        skipped_count += 1
                
                processed_count += 1
                
            except Exception as e:
                errors.append(f"{uploaded_file.name}: {str(e)}")
            
            progress_bar.progress((idx + 1) / total_files)
        
        # Save Excel file
        wb.save(st.session_state.excel_file)
        
        # Display results
        status_text.empty()
        progress_bar.empty()
        
        st.success(f"✅ Traitement terminé !")
        
        # Affichage des résultats généraux
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("📄 Fichiers traités", f"{processed_count}/{total_files}")
        with col2:
            st.metric("✅ Entrées ajoutées", added_count)
        with col3:
            st.metric("⚠️ Doublons ignorés", skipped_count)
        with col4:
            st.metric("❌ Erreurs", len(errors))
        
        # Affichage détaillé des entrées ajoutées
        if added_entries:
            st.markdown("### ✅ Entrées ajoutées dans Excel")
            entries_df = pd.DataFrame(added_entries)
            st.dataframe(
                entries_df,
                width='stretch',
                hide_index=True,
                column_config={
                    "fichier": "📁 Fichier",
                    "numero": "🔢 Numéro",
                    "nom": "👤 Nom",
                    "info": "ℹ️ Info"
                }
            )
        
        # Affichage des erreurs
        if errors:
            st.markdown("### ❌ Erreurs rencontrées")
            for error in errors:
                st.error(f"⚠️ {error}")
        
        # Show OCR text preview for all processed files
        if processed_count > 0:
            with st.expander("🔍 Aperçu du texte OCR extrait (pour débogage)", expanded=False):
                # Store OCR texts during processing
                ocr_previews = []
                for idx, uploaded_file in enumerate(uploaded_files[:5]):  # Show max 5 files
                    try:
                        file_bytes = uploaded_file.read()
                        uploaded_file.seek(0)  # Reset
                        
                        if uploaded_file.name.lower().endswith('.pdf') and PDF_SUPPORT:
                            try:
                                images = convert_from_bytes(file_bytes, dpi=200)
                                if images and len(images) > 0 and OCR_AVAILABLE and OCR_READER:
                                    img_array = np.array(images[0])
                                    ocr_results = OCR_READER.readtext(img_array)
                                    # Format similar to process_image
                                    sorted_results = sorted(ocr_results, key=lambda x: (x[0][0][1] + x[0][2][1]) / 2)
                                    text_parts = []
                                    prev_y = None
                                    current_line = []
                                    for (bbox, text, confidence) in sorted_results:
                                        if confidence > 0.3:
                                            current_y = (bbox[0][1] + bbox[2][1]) / 2
                                            if prev_y is not None and abs(current_y - prev_y) > 30:
                                                if current_line:
                                                    text_parts.append(" ".join(current_line))
                                                    current_line = []
                                            current_line.append(text.strip())
                                            prev_y = current_y
                                    if current_line:
                                        text_parts.append(" ".join(current_line))
                                    ocr_text = "\n".join(text_parts)
                                    if ocr_text.strip():
                                        ocr_previews.append((uploaded_file.name, ocr_text))
                            except:
                                pass
                        elif uploaded_file.name.lower().endswith(('.png', '.jpg', '.jpeg')):
                            if OCR_AVAILABLE and OCR_READER:
                                try:
                                    image = Image.open(io.BytesIO(file_bytes))
                                    img_array = np.array(image)
                                    ocr_results = OCR_READER.readtext(img_array)
                                    sorted_results = sorted(ocr_results, key=lambda x: (x[0][0][1] + x[0][2][1]) / 2)
                                    text_parts = []
                                    prev_y = None
                                    current_line = []
                                    for (bbox, text, confidence) in sorted_results:
                                        if confidence > 0.3:
                                            current_y = (bbox[0][1] + bbox[2][1]) / 2
                                            if prev_y is not None and abs(current_y - prev_y) > 30:
                                                if current_line:
                                                    text_parts.append(" ".join(current_line))
                                                    current_line = []
                                            current_line.append(text.strip())
                                            prev_y = current_y
                                    if current_line:
                                        text_parts.append(" ".join(current_line))
                                    ocr_text = "\n".join(text_parts)
                                    if ocr_text.strip():
                                        ocr_previews.append((uploaded_file.name, ocr_text))
                                except:
                                    pass
                    except:
                        pass
                
                # Display OCR previews
                if ocr_previews:
                    for filename, ocr_text in ocr_previews:
                        st.markdown(f"**📄 {filename}:**")
                        st.text_area(
                            f"Texte OCR extrait de {filename}:",
                            ocr_text[:2000],  # First 2000 chars
                            height=150,
                            key=f"ocr_preview_{filename}",
                            label_visibility="collapsed"
                        )
                        st.markdown("---")
                else:
                    st.info("Aucun texte OCR disponible pour l'aperçu")

st.markdown("---")

# Display Excel data
st.header("📋 Données du Fichier Excel")

try:
    if os.path.exists(st.session_state.excel_file):
        wb = load_workbook(st.session_state.excel_file)
        ws = wb.active
        
        # Read data
        data = []
        headers = [cell.value for cell in ws[1]]
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[0] is not None:  # Skip empty rows
                data.append(list(row))
        
        if data:
            df = pd.DataFrame(data, columns=headers)
            # Sort by Date column if it exists
            if "Date" in df.columns:
                df = df.sort_values("Date", ascending=False)
            elif len(df.columns) > 3:
                df = df.sort_values(df.columns[3], ascending=False)
            
            # Statistics
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("📝 Total d'entrées", len(df))
            with col2:
                if "Nom" in df.columns:
                    unique_noms = df['Nom'].nunique()
                    st.metric("👤 Clients uniques", unique_noms)
                else:
                    st.metric("👤 Clients", "N/A")
            with col3:
                if "Numero" in df.columns:
                    unique_numeros = df['Numero'].nunique()
                    st.metric("🔢 Bons uniques", unique_numeros)
                else:
                    st.metric("🔢 Bons", "N/A")
            
            st.markdown("---")
            
            # Display table
            st.subheader("📊 Liste complète")
            st.dataframe(
                df,
                width='stretch',
                hide_index=True
            )
            
            # Download buttons
            col1, col2 = st.columns(2)
            with col1:
                csv = df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Télécharger en CSV",
                    data=csv,
                    file_name=f"bons_commande_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
            with col2:
                if os.path.exists(st.session_state.excel_file):
                    with open(st.session_state.excel_file, "rb") as f:
                        excel_data = f.read()
                    st.download_button(
                        label="📥 Télécharger Excel",
                        data=excel_data,
                        file_name=st.session_state.excel_file,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
        else:
            st.info("📭 Aucune donnée dans le fichier Excel pour le moment.")
    else:
        st.info("📄 Aucun fichier Excel trouvé. Téléchargez des fichiers pour commencer.")
        
except Exception as e:
    st.error(f"❌ Erreur lors de la lecture du fichier Excel: {str(e)}")

st.markdown("---")
st.markdown("### 📝 Instructions")
st.info("""
1. **Sélectionnez un fichier Excel** dans la barre latérale (ou créez-en un nouveau)
2. **Téléchargez un ou plusieurs fichiers** PDF ou PNG contenant des bons de commande
3. **Cliquez sur "Traiter les fichiers"** pour extraire les informations avec OCR
4. **Les données sont automatiquement ajoutées** dans le fichier Excel choisi
5. **Consultez les résultats** dans le tableau ci-dessous
""")
