# 📄 Scanner de Bons de Commande

Application complète pour scanner des bons de commande avec OCR et sauvegarde automatique dans Excel.

## 🏗️ Architecture

- **📱 App Expo (React Native)** : Prend une photo et l'envoie au serveur
- **💻 Serveur Python (Flask)** : Reçoit l'image, effectue l'OCR avec Tesseract, extrait les données et les enregistre dans Excel
- **📊 Interface Streamlit** : Affiche les données en temps réel

## 🚀 Installation

### 1. Serveur Python

```bash
cd server
pip install -r requirements.txt
```

**⚠️ IMPORTANT : Installation de Tesseract OCR**

L'OCR se fait côté serveur. Vous devez installer Tesseract :

- **Windows** : Consultez `server/INSTALL_TESSERACT.md` pour les instructions
- Téléchargez depuis : https://github.com/UB-Mannheim/tesseract/wiki
- Ajoutez les langues françaises si nécessaire (pour OCR en français)

### 2. App Mobile Expo

```bash
cd mobile
npm install
```

**Note** : L'app utilise Expo SDK 54 (compatible avec Expo Go actuel)

## ▶️ Utilisation

### 1. Démarrer le serveur Flask

```bash
cd server
python app.py
```

Le serveur démarre sur `http://0.0.0.0:5000`

### 2. Démarrer l'interface Streamlit (optionnel)

Dans un nouveau terminal :

```bash
cd server
streamlit run streamlit_app.py
```

L'interface est accessible sur `http://localhost:8501`

### 3. Démarrer l'app Expo

```bash
cd mobile
npx expo start
```

Puis :
- Scannez le QR code avec **Expo Go** sur Android
- Ou utilisez l'appareil photo sur iOS pour scanner le QR code

### 4. Configuration de l'IP

⚠️ **IMPORTANT** : Modifiez l'IP du serveur dans `mobile/App.js` :

```javascript
const SERVER_URL = "http://VOTRE_IP_PC:5000";
```

Pour trouver l'IP de votre PC :
- **Windows** : `ipconfig` dans PowerShell
- **Mac/Linux** : `ifconfig` dans le terminal
- Utilisez l'IP locale (ex: `192.168.1.100`)

Assurez-vous que votre téléphone et votre PC sont sur le **même réseau WiFi**.

## 📋 Fonctionnalités

### ✅ Vérification des doublons
Le serveur vérifie automatiquement si une entrée existe déjà dans Excel avant de l'ajouter.

### 📊 Affichage en temps réel
L'interface Streamlit affiche :
- Les données ajoutées
- Le nombre total d'entrées
- Une confirmation visuelle de l'ajout

### 🔍 Extraction automatique
L'OCR côté serveur extrait automatiquement :
- Numéro du bon
- Nom du client
- Informations produit

L'image est envoyée au serveur qui fait l'OCR avec Tesseract (plus fiable que les solutions mobiles)

### ✏️ Mode manuel
Si l'OCR ne détecte pas correctement les informations, vous pouvez les saisir manuellement.

## 📁 Structure du projet

```
scann_docs/
├── server/
│   ├── app.py              # Serveur Flask
│   ├── streamlit_app.py    # Interface Streamlit
│   ├── requirements.txt    # Dépendances Python
│   └── bons_commande.xlsx  # Fichier Excel (créé automatiquement)
├── mobile/
│   ├── App.js              # Application React Native
│   ├── package.json        # Dépendances Node.js
│   └── app.json            # Configuration Expo
└── README.md
```

## 🔧 API Endpoints

### `POST /add`
Ajoute une nouvelle entrée dans Excel.

**Body:**
```json
{
  "numero": "BC-2024-001",
  "nom": "Jean Dupont",
  "info": "Produit XYZ - Quantité: 10"
}
```

**Réponses:**
- `200` : Données ajoutées avec succès
- `409` : Doublon détecté
- `400` : Données invalides
- `500` : Erreur serveur

### `GET /get`
Récupère toutes les entrées depuis Excel.

### `GET /health`
Vérifie que le serveur est en ligne.

## 🐛 Dépannage

### Le téléphone ne peut pas se connecter au serveur

1. Vérifiez que le serveur Flask est démarré
2. Vérifiez l'IP dans `mobile/App.js`
3. Assurez-vous que le téléphone et le PC sont sur le même WiFi
4. Désactivez temporairement le pare-feu Windows si nécessaire

### L'OCR ne détecte pas le texte

1. Assurez-vous d'avoir un bon éclairage
2. Placez le document à plat
3. Utilisez le mode manuel pour saisir les données

### Erreur "Module not found"

Installez les dépendances :
- Python : `pip install -r server/requirements.txt`
- Node : `cd mobile && npm install`

## 📝 Notes

- Le fichier Excel est créé automatiquement au premier lancement
- Les doublons sont détectés en comparant numero, nom et info
- La date d'ajout est enregistrée automatiquement

## 📄 Licence

Projet personnel - Utilisation libre

