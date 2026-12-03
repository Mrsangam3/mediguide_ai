/**
 * MediGuide AI — Runtime & Mobile Backend Configuration
 *
 * When deployed as a standard Flask web app, relative "/api/..." URLs are used.
 * When packaged as a Capacitor Android/iOS mobile app, set API_BASE_URL to your
 * live HTTPS Flask backend URL (for example on Vercel, Render, or Railway)
 * before building Play Store (.aab) or App Store (.ipa) releases.
 */
window.MEDIGUIDE_CONFIG = {
    API_BASE_URL: "https://mediguide-ai-sigma.vercel.app/",
    DEFAULT_LOCAL_ANDROID_URL: "http://10.0.2.2:5000",
    APP_VERSION: "2.4.0"
};
