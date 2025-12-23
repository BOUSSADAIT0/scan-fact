# 🚀 Démarrage Rapide

## ✅ Problèmes résolus

1. ✅ **SDK Expo** : Mis à jour vers SDK 54 (compatible avec Expo Go)
2. ✅ **OCR** : Déplacé côté serveur Python avec Tesseract (plus fiable)
3. ✅ **Dépendances** : Toutes les dépendances corrigées

## 📋 Étapes de démarrage

### 1. Installer Tesseract (OBLIGATOIRE pour l'OCR)

**Windows** :
1. Téléchargez : https://github.com/UB-Mannheim/tesseract/wiki
2. Installez dans `C:\Program Files\Tesseract-OCR`
3. Consultez `server/INSTALL_TESSERACT.md` pour plus de détails

### 2. Installer les dépendances Python

```powershell
cd server
pip install -r requirements.txt
```

### 3. Installer les dépendances Node.js

```powershell
cd mobile
npm install
```

### 4. Configurer l'IP du serveur

Ouvrez `mobile/App.js` ligne 16 et modifiez :

```javascript
const SERVER_URL = "http://VOTRE_IP_PC:5000";
```

Trouvez votre IP avec :
```powershell
ipconfig
```
Recherchez "IPv4 Address" (ex: 192.168.1.100)

### 5. Démarrer le serveur Flask

```powershell
cd server
python app.py
```

Vous devriez voir : `🚀 Serveur Flask démarré sur http://0.0.0.0:5000`

### 6. (Optionnel) Démarrer Streamlit

Dans un **nouveau terminal** :

```powershell
cd server
streamlit run streamlit_app.py
```

Interface disponible sur : http://localhost:8501

### 7. Lancer l'app mobile

```powershell
cd mobile
npx expo start
```

Scannez le QR code avec **Expo Go** sur votre téléphone.

## 🧪 Test

1. Ouvrez l'app sur votre téléphone
2. Appuyez sur "📸 Scanner"
3. Prenez une photo d'un bon de commande
4. L'OCR extraira automatiquement les données
5. Vérifiez dans Streamlit ou dans `bons_commande.xlsx`

## ❓ Problèmes courants

### "Tesseract not found"
- Installez Tesseract (étape 1)
- Vérifiez que le chemin dans `server/app.py` est correct

### "Cannot connect to server"
- Vérifiez l'IP dans `mobile/App.js`
- Assurez-vous que le serveur Flask est démarré
- Vérifiez que le téléphone et PC sont sur le même WiFi
- Désactivez temporairement le pare-feu Windows si nécessaire

### "SDK version mismatch"
- Le projet utilise maintenant SDK 54
- Réinstallez les dépendances : `cd mobile && npm install`

## 📝 Notes

- **Mode manuel** : Si l'OCR ne fonctionne pas, utilisez le bouton "✏️ Mode Manuel"
- **Doublons** : Le serveur vérifie automatiquement les doublons avant d'ajouter
- **Fichier Excel** : Créé automatiquement dans `server/bons_commande.xlsx`

