// Configuración conectada automáticamente al proyecto Firebase: distripako-c6172

export const firebaseConfig = {
  apiKey: "AIzaSyAIUf32b4taGB2c8r-j864K_JJnM10VgYE",
  authDomain: "distripako-c6172.firebaseapp.com",
  projectId: "distripako-c6172",
  storageBucket: "distripako-c6172.firebasestorage.app",
  messagingSenderId: "660252366028",
  appId: "1:660252366028:web:166fadf3cd1a80c3ed1e69",
  measurementId: "G-GVSV3TVM90",
};

export function isFirebaseConfigured() {
  return Boolean(firebaseConfig.apiKey && !firebaseConfig.apiKey.startsWith("PEGA_AQUI"));
}
