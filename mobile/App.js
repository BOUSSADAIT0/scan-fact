import React, { useRef, useState } from "react";
import {
  View,
  Text,
  Button,
  StyleSheet,
  Alert,
  ScrollView,
  ActivityIndicator,
  TouchableOpacity,
  TextInput,
} from "react-native";
import { CameraView, useCameraPermissions } from "expo-camera";

const SERVER_URL = "http://172.20.10.11:5000"; // ⚠️ CHANGEZ CETTE IP PAR L'IP DE VOTRE PC

export default function App() {
  const [permission, requestPermission] = useCameraPermissions();
  const cameraRef = useRef(null);
  const [scannedText, setScannedText] = useState("");
  const [extractedData, setExtractedData] = useState({
    numero: "",
    nom: "",
    info: "",
  });
  const [loading, setLoading] = useState(false);
  const [manualMode, setManualMode] = useState(false);

  if (!permission) {
    return <View style={styles.container}><Text>Chargement...</Text></View>;
  }

  if (!permission.granted) {
    return (
      <View style={styles.container}>
        <Text style={styles.title}>📷 Accès à la caméra requis</Text>
        <Text style={styles.description}>
          L'application a besoin d'accéder à votre caméra pour scanner les bons
          de commande.
        </Text>
        <Button title="Autoriser la caméra" onPress={requestPermission} />
      </View>
    );
  }

  const extractField = (text, keywords) => {
    const lines = text.split("\n");
    for (const line of lines) {
      for (const keyword of keywords) {
        if (line.toLowerCase().includes(keyword.toLowerCase())) {
          // Try different separators
          const separators = [":", "-", "=", " "];
          for (const sep of separators) {
            const parts = line.split(sep);
            if (parts.length > 1) {
              return parts[parts.length - 1].trim();
            }
          }
          return line.replace(keyword, "").trim();
        }
      }
    }
    return "";
  };

  const extractData = (text) => {
    const numero = extractField(text, ["bon", "numero", "numéro", "n°", "n ", "commande", "ref"]);
    const nom = extractField(text, ["nom", "client", "name", "client:", "client "]);
    const info = extractField(text, ["produit", "article", "info", "description", "item"]);

    return { numero, nom, info };
  };

  const sendToServer = async (data) => {
    try {
      const response = await fetch(`${SERVER_URL}/add`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(data),
      });

      const result = await response.json();

      if (response.status === 200 || response.status === 201) {
        Alert.alert(
          "✅ Succès",
          result.message || "Données ajoutées avec succès dans Excel!",
          [{ text: "OK" }]
        );
        // Reset fields
        setExtractedData({ numero: "", nom: "", info: "" });
        setScannedText("");
      } else if (response.status === 409) {
        Alert.alert(
          "⚠️ Doublon",
          "Cette entrée existe déjà dans le fichier Excel.",
          [{ text: "OK" }]
        );
      } else {
        Alert.alert("❌ Erreur", result.message || "Erreur lors de l'envoi des données");
      }
    } catch (error) {
      Alert.alert(
        "❌ Erreur de connexion",
        `Impossible de se connecter au serveur.\n\nAssurez-vous que:\n1. Le serveur Python est démarré\n2. Votre téléphone et PC sont sur le même réseau WiFi\n3. L'IP du serveur est correcte: ${SERVER_URL}\n\nErreur: ${error.message}`
      );
    } finally {
      setLoading(false);
    }
  };

  const scanDocument = async () => {
    if (!cameraRef.current) {
      Alert.alert("Erreur", "Caméra non disponible");
      return;
    }

    setLoading(true);
    try {
      // Take picture with base64
      const photo = await cameraRef.current.takePictureAsync({
        quality: 0.8,
        base64: true,
      });

      // Send image to server for OCR processing
      const response = await fetch(`${SERVER_URL}/scan`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          image: photo.base64,
        }),
      });

      const result = await response.json();

      if (response.status === 200) {
        // Display scanned text
        if (result.text) {
          setScannedText(result.text);
        }

        // Display extracted data
        if (result.data) {
          setExtractedData(result.data);
          
          // Auto-send to Excel if data extracted
          if (result.data.numero || result.data.nom || result.data.info) {
            await sendToServer(result.data);
          } else {
            Alert.alert(
              "⚠️ Données incomplètes",
              "Texte scanné mais impossible d'extraire les informations. Utilisez le mode manuel pour saisir les données."
            );
          }
        } else {
          Alert.alert(
            "⚠️ Aucun texte détecté",
            "Essayez de mieux éclairer le document ou utilisez le mode manuel."
          );
        }
      } else {
        Alert.alert("❌ Erreur OCR", result.message || "Erreur lors du traitement de l'image");
      }
    } catch (error) {
      Alert.alert("❌ Erreur", `Erreur lors du scan: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleManualSubmit = () => {
    if (!extractedData.numero && !extractedData.nom && !extractedData.info) {
      Alert.alert("Erreur", "Veuillez remplir au moins un champ");
      return;
    }
    setLoading(true);
    sendToServer(extractedData);
  };

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>📄 Scanner Bon de Commande</Text>
        <Text style={styles.subtitle}>
          Serveur: {SERVER_URL}
        </Text>
      </View>

      {!manualMode ? (
        <>
          <CameraView
            ref={cameraRef}
            style={styles.camera}
            facing="back"
          />

          <View style={styles.buttonContainer}>
            <TouchableOpacity
              style={[styles.scanButton, loading && styles.buttonDisabled]}
              onPress={scanDocument}
              disabled={loading}
            >
              {loading ? (
                <ActivityIndicator color="#fff" />
              ) : (
                <Text style={styles.scanButtonText}>📸 Scanner</Text>
              )}
            </TouchableOpacity>
          </View>
        </>
      ) : null}

      <View style={styles.manualContainer}>
        <TouchableOpacity
          style={styles.toggleButton}
          onPress={() => setManualMode(!manualMode)}
        >
          <Text style={styles.toggleButtonText}>
            {manualMode ? "📷 Mode Caméra" : "✏️ Mode Manuel"}
          </Text>
        </TouchableOpacity>

        {manualMode && (
          <View style={styles.formContainer}>
            <Text style={styles.label}>Numéro de bon:</Text>
            <TextInput
              style={styles.input}
              value={extractedData.numero}
              onChangeText={(text) =>
                setExtractedData({ ...extractedData, numero: text })
              }
              placeholder="Ex: BC-2024-001"
            />

            <Text style={styles.label}>Nom du client:</Text>
            <TextInput
              style={styles.input}
              value={extractedData.nom}
              onChangeText={(text) =>
                setExtractedData({ ...extractedData, nom: text })
              }
              placeholder="Ex: Jean Dupont"
            />

            <Text style={styles.label}>Information produit:</Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              value={extractedData.info}
              onChangeText={(text) =>
                setExtractedData({ ...extractedData, info: text })
              }
              placeholder="Ex: Produit XYZ - Quantité: 10"
              multiline
              numberOfLines={3}
            />

            <TouchableOpacity
              style={[styles.submitButton, loading && styles.buttonDisabled]}
              onPress={handleManualSubmit}
              disabled={loading}
            >
              {loading ? (
                <ActivityIndicator color="#fff" />
              ) : (
                <Text style={styles.submitButtonText}>✅ Envoyer</Text>
              )}
            </TouchableOpacity>
          </View>
        )}
      </View>

      {scannedText ? (
        <View style={styles.textContainer}>
          <Text style={styles.sectionTitle}>📝 Texte scanné:</Text>
          <ScrollView style={styles.textBox}>
            <Text style={styles.scannedText}>{scannedText}</Text>
          </ScrollView>
        </View>
      ) : null}

      {extractedData.numero || extractedData.nom || extractedData.info ? (
        <View style={styles.extractedContainer}>
          <Text style={styles.sectionTitle}>📋 Données extraites:</Text>
          <View style={styles.extractedBox}>
            <Text style={styles.extractedLabel}>Numéro:</Text>
            <Text style={styles.extractedValue}>{extractedData.numero || "N/A"}</Text>

            <Text style={styles.extractedLabel}>Nom:</Text>
            <Text style={styles.extractedValue}>{extractedData.nom || "N/A"}</Text>

            <Text style={styles.extractedLabel}>Info:</Text>
            <Text style={styles.extractedValue}>{extractedData.info || "N/A"}</Text>
          </View>
        </View>
      ) : null}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#f5f5f5",
  },
  header: {
    backgroundColor: "#2196F3",
    padding: 20,
    alignItems: "center",
  },
  title: {
    fontSize: 24,
    fontWeight: "bold",
    color: "#fff",
    marginBottom: 5,
  },
  subtitle: {
    fontSize: 12,
    color: "#fff",
    opacity: 0.9,
  },
  camera: {
    width: "100%",
    height: 300,
    marginVertical: 10,
  },
  buttonContainer: {
    padding: 20,
    alignItems: "center",
  },
  scanButton: {
    backgroundColor: "#4CAF50",
    paddingVertical: 15,
    paddingHorizontal: 40,
    borderRadius: 25,
    elevation: 3,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.25,
    shadowRadius: 3.84,
  },
  scanButtonText: {
    color: "#fff",
    fontSize: 18,
    fontWeight: "bold",
  },
  buttonDisabled: {
    opacity: 0.6,
  },
  manualContainer: {
    padding: 20,
  },
  toggleButton: {
    backgroundColor: "#FF9800",
    padding: 12,
    borderRadius: 10,
    alignItems: "center",
    marginBottom: 15,
  },
  toggleButtonText: {
    color: "#fff",
    fontSize: 16,
    fontWeight: "bold",
  },
  formContainer: {
    backgroundColor: "#fff",
    padding: 15,
    borderRadius: 10,
    elevation: 2,
  },
  label: {
    fontSize: 16,
    fontWeight: "600",
    marginTop: 10,
    marginBottom: 5,
    color: "#333",
  },
  input: {
    borderWidth: 1,
    borderColor: "#ddd",
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    backgroundColor: "#fff",
  },
  textArea: {
    height: 80,
    textAlignVertical: "top",
  },
  submitButton: {
    backgroundColor: "#2196F3",
    padding: 15,
    borderRadius: 10,
    alignItems: "center",
    marginTop: 20,
  },
  submitButtonText: {
    color: "#fff",
    fontSize: 18,
    fontWeight: "bold",
  },
  textContainer: {
    padding: 20,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: "bold",
    marginBottom: 10,
    color: "#333",
  },
  textBox: {
    backgroundColor: "#fff",
    padding: 15,
    borderRadius: 10,
    maxHeight: 200,
    borderWidth: 1,
    borderColor: "#ddd",
  },
  scannedText: {
    fontSize: 14,
    color: "#666",
    fontFamily: "monospace",
  },
  extractedContainer: {
    padding: 20,
    paddingTop: 0,
  },
  extractedBox: {
    backgroundColor: "#fff",
    padding: 15,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: "#ddd",
  },
  extractedLabel: {
    fontSize: 14,
    fontWeight: "600",
    color: "#666",
    marginTop: 10,
  },
  extractedValue: {
    fontSize: 16,
    color: "#333",
    marginBottom: 5,
  },
  description: {
    fontSize: 14,
    color: "#666",
    textAlign: "center",
    marginVertical: 20,
    paddingHorizontal: 20,
  },
});

