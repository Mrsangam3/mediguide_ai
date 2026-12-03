# MediGuide AI — Android & iOS Store Build Guide

MediGuide AI is packaged as a cross-platform native mobile app using **Capacitor** (`com.mediguide.ai`) while keeping your existing web UI, 4-tier safety triage engine, and Flask + Groq backend.

---

## 1. Architecture Overview

- **Native Shell (`android/` & `ios/`)**: Wraps the compiled static frontend (`www/`) inside native Android (Gradle/Android Studio) and iOS (Xcode) projects.
- **Hosted Flask API (`app.py`)**: Keeps `GROQ_API_KEY` and MySQL credentials safely on the server instead of exposing secrets inside the mobile binary.
- **Stateless Mobile Sessions (`X-Session-Token`)**: Because mobile WebViews (especially iOS `WKWebView`) block third-party cookies across origins, `app.py` supports signed `X-Session-Token` headers alongside standard web cookies, preserving multi-step Caution triage flows and conversation context.
- **Offline Bundled Assets**: `marked`, `dompurify`, `Font Awesome`, and the local fallback medicine directory are bundled directly inside `www/static/vendor/`.

---

## 2. Configure Your Live Backend URL

Before building a Play Store or App Store release:

1. Deploy your Flask backend (`app.py`, `triage.py`, `database.py`, `red_flags.json`) over **HTTPS** (e.g., Vercel, Render, Railway, or Fly.io) with `GROQ_API_KEY` and `SECRET_KEY` configured in environment variables.
2. Open [`static/js/config.js`](static/js/config.js) and replace the placeholder URL:
   ```js
   window.MEDIGUIDE_CONFIG = {
       API_BASE_URL: "https://your-real-backend.vercel.app",
       DEFAULT_LOCAL_ANDROID_URL: "http://10.0.2.2:5000",
       APP_VERSION: "2.4.0"
   };
   ```
3. Rebuild and sync the mobile projects:
   ```bash
   npm run mobile:sync
   ```

> **Local Testing Tip:** On an Android Emulator, you can run `python app.py` locally and tap the **Server Settings** icon in the mobile app's sidebar footer to set `http://10.0.2.2:5000` without rebuilding.

---

## 3. Build for Google Play Store (Android `.aab`)

### Prerequisites (on Windows / macOS / Linux)
- **Android Studio** (includes Android SDK & JDK 17+)

### Steps
1. Sync latest web assets:
   ```bash
   npm run mobile:sync
   ```
2. Open the Android project:
   ```bash
   npm run android:open
   ```
3. Wait for Gradle sync to complete in Android Studio.
4. Generate a signed App Bundle (`.aab`):
   - Menu: **Build → Generate Signed Bundle / APK...**
   - Choose **Android App Bundle** → **Next**
   - Create or select your upload **Keystore (`.jks`)** (back this file up safely—you need it for every future Play Store update!)
   - Select **release** build variant → **Finish**
5. Upload the generated `android/app/release/app-release.aab` in **Google Play Console**.

---

## 4. Build for Apple App Store (iOS `.ipa`)

### Prerequisites
- **macOS** with **Xcode 15+** and **CocoaPods** (`sudo gem install cocoapods`)
- Active **Apple Developer Program** membership
*(If you only have a Windows PC, you can build and sign the `ios/` folder using a cloud CI service such as Codemagic, Xcode Cloud, or GitHub Actions `macos-latest`.)*

### Steps
1. On macOS, sync and install iOS CocoaPods:
   ```bash
   npm install
   npm run mobile:sync
   cd ios/App && pod install && cd ../..
   ```
2. Open Xcode:
   ```bash
   npm run ios:open
   ```
3. In Xcode, select the **App** target → **Signing & Capabilities**:
   - Choose your **Team**
   - Confirm Bundle Identifier is `com.mediguide.ai` (or your own reverse-domain ID)
4. Select **Any iOS Device (arm64)** as the build destination.
5. Menu: **Product → Archive** → **Distribute App → App Store Connect → Upload**.

---

## 5. Play Store & App Store Compliance Checklist (Health Apps)

Because MediGuide AI provides health and medication information, both stores review health-related apps carefully:

1. **Medical Disclaimer**: Already built into the welcome screen and Legal Disclaimer modal—do not remove it.
2. **Privacy Policy URL**: Host a public HTTPS privacy policy page explaining what chat messages are sent to your Flask/Groq backend and add that URL in Google Play Console & App Store Connect.
3. **Google Play Health Apps Declaration**: Complete the *Health* declaration in Play Console App Content (categorize as informational/educational health reference, not a medical device).
4. **Permissions Justification**:
   - `INTERNET`: Required for AI health assistant responses.
   - *(Android)* `RECORD_AUDIO` is omitted from `AndroidManifest.xml` to keep Play Store permissions minimal; users can use their Android keyboard's built-in voice dictation.
   - *(iOS)* `NSMicrophoneUsageDescription` and `NSSpeechRecognitionUsageDescription` are included in `Info.plist` if WebKit requests voice input.
5. **Version Bumps**: For future releases, increment `versionCode` / `versionName` in `android/app/build.gradle` and `MARKETING_VERSION` / `CURRENT_PROJECT_VERSION` in Xcode (`ios/App/App.xcodeproj`).
