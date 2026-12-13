# Distripako CRM — Bot Comercial 24/7 con Firebase y GitHub Actions

Sistema completo y gratuito ($0/mes) para detectar clientes potenciales de dotaciones y uniformes 24/7 en **Medellín, Antioquia y toda Colombia**, y gestionarlos en tiempo real desde tu celular o computador.

## Fuentes que busca el bot automáticamente cada 6 horas
1. **SECOP II** — Licitaciones públicas de dotación, uniformes, calzado y EPP.
2. **SuperSociedades** — Grandes empresas reales de Antioquia (con link directo a LinkedIn Compras/RRHH).
3. **OpenStreetMap (Valle de Aburrá)** — Restaurantes, hoteles, clínicas, talleres e industrias con extracción automática de correos públicos desde sus sitios web.
4. **Radar de Noticias y Expansión (Google News RSS)** — Empresas que abren nuevas plantas, restaurantes, hoteles, clínicas, inician obras o contratan personal masivamente.

---

## Cómo activarlo 24/7 con tu proyecto Firebase `"distripako"`

### Paso 1: Activar Firestore y Authentication en Firebase Console
1. Entra a [Firebase Console](https://console.firebase.google.com/) y abre tu proyecto **`distripako`**.
2. En el menú izquierdo, activa **Firestore Database** (en modo producción).
3. Activa **Authentication -> Sign-in method -> Correo electrónico/contraseña** y crea tu usuario (correo + clave para entrar a tu App).

### Paso 2: Conectar la App Web (`web/firebase-config.js`)
1. En Firebase Console -> **Configuración del proyecto (engranaje)** -> **Tus apps** -> crea una **App Web (`</>`)**.
2. Copia el objeto `firebaseConfig` y pégalo en `web/firebase-config.js`.
3. Publica tu App gratis en Firebase Hosting (se podrá abrir desde tu celular e instalar como App):
   ```bash
   npx firebase-tools login
   npx firebase-tools use distripako
   npx firebase-tools deploy
   ```

### Paso 3: Activar el Bot 24/7 en GitHub Actions (Gratis)
1. En Firebase Console -> **Configuración del proyecto** -> **Cuentas de servicio** -> **Generar nueva clave privada** (descarga un archivo `.json`).
   - *(Opcional para probar desde tu PC: renómbralo a `firebase-service-account.json` en esta carpeta y corre `.venv/bin/python sync_bot.py`.)*
2. Sube este proyecto a un repositorio **privado** en GitHub.
3. En tu repositorio de GitHub ve a **Settings -> Secrets and variables -> Actions -> New repository secret**:
   - Nombre: `FIREBASE_SERVICE_ACCOUNT_JSON`
   - Valor: pega todo el contenido del archivo `.json` que descargaste.
4. Ve a la pestaña **Actions -> Bot Comercial Distripako 24/7 -> Run workflow** para lanzar la primera búsqueda inmediata. A partir de ahí correrá **solo cada 6 horas, 24/7**.
