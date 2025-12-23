# 📦 Installation d'EasyOCR (Meilleur OCR)

EasyOCR est beaucoup plus performant que Tesseract, surtout pour le français.

## Installation

### Étape 1 : Installer EasyOCR

```powershell
pip install easyocr
```

**Note** : La première fois, EasyOCR téléchargera les modèles de langues (français et anglais). Cela peut prendre quelques minutes et nécessite une connexion Internet.

### Étape 2 : Vérifier l'installation

```python
import easyocr
reader = easyocr.Reader(['fr', 'en'], gpu=False)
print("EasyOCR installé avec succès !")
```

## ⚡ Avantages d'EasyOCR vs Tesseract

- ✅ **Beaucoup plus précis** pour le français
- ✅ **Meilleure détection** de texte dans les images
- ✅ **Support multilingue** natif
- ✅ **Fonctionne sans installation système** (pas besoin de Poppler pour l'OCR)
- ✅ **Gestion automatique** de la qualité d'image

## 📝 Note

- Le premier lancement peut prendre 1-2 minutes (téléchargement des modèles)
- Utilise le CPU par défaut (gpu=False pour compatibilité)
- Les modèles sont téléchargés une seule fois puis mis en cache

## 🚀 Après installation

Redémarrez Streamlit :

```powershell
cd server
streamlit run streamlit_app.py
```

EasyOCR remplace maintenant Tesseract et devrait donner de bien meilleurs résultats !


