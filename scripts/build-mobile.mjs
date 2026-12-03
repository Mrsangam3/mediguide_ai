import fs from "node:fs";
import path from "node:path";

const rootDir = process.cwd();
const wwwDir = path.join(rootDir, "www");
const staticSrc = path.join(rootDir, "static");
const staticDest = path.join(wwwDir, "static");
const vendorDest = path.join(staticDest, "vendor");
const templatePath = path.join(rootDir, "templates", "index.html");

function copyDirRecursive(src, dest) {
    fs.mkdirSync(dest, { recursive: true });
    for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
        const srcPath = path.join(src, entry.name);
        const destPath = path.join(dest, entry.name);
        if (entry.isDirectory()) {
            copyDirRecursive(srcPath, destPath);
        } else {
            fs.copyFileSync(srcPath, destPath);
        }
    }
}

function copyIfExists(src, dest) {
    if (!fs.existsSync(src)) return false;
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.copyFileSync(src, dest);
    return true;
}

// 1. Clean and recreate www/
fs.rmSync(wwwDir, { recursive: true, force: true });
fs.mkdirSync(wwwDir, { recursive: true });

// 2. Copy static assets
copyDirRecursive(staticSrc, staticDest);

// 3. Bundle offline vendor libraries from node_modules when installed
const nodeModules = path.join(rootDir, "node_modules");
const hasMarked = copyIfExists(
    path.join(nodeModules, "marked", "marked.min.js"),
    path.join(vendorDest, "marked.min.js")
);
const hasDomPurify = copyIfExists(
    path.join(nodeModules, "dompurify", "dist", "purify.min.js"),
    path.join(vendorDest, "purify.min.js")
);
const faCssSrc = path.join(nodeModules, "@fortawesome", "fontawesome-free", "css", "all.min.css");
const faWebfontsSrc = path.join(nodeModules, "@fortawesome", "fontawesome-free", "webfonts");
const hasFontAwesome = fs.existsSync(faCssSrc) && fs.existsSync(faWebfontsSrc);
if (hasFontAwesome) {
    copyIfExists(faCssSrc, path.join(vendorDest, "fontawesome", "css", "all.min.css"));
    copyDirRecursive(faWebfontsSrc, path.join(vendorDest, "fontawesome", "webfonts"));
}

// 4. Generate mobile-ready www/index.html from templates/index.html
let html = fs.readFileSync(templatePath, "utf8");

// Convert Flask url_for static paths into relative static paths
html = html.replace(
    /\{\{\s*url_for\(\s*['"]static['"]\s*,\s*filename=['"]([^'"]+)['"]\s*\)\s*\}\}/g,
    "./static/$1"
);

// Use bundled local libraries for offline resilience when available
if (hasFontAwesome) {
    html = html.replace(
        /<link\s+rel="stylesheet"\s+href="https:\/\/cdnjs\.cloudflare\.com\/ajax\/libs\/font-awesome\/[^"]+"\s*[^>]*>/i,
        '<link rel="stylesheet" href="./static/vendor/fontawesome/css/all.min.css">'
    );
}
if (hasMarked) {
    html = html.replace(
        /<script\s+src="https:\/\/cdn\.jsdelivr\.net\/npm\/marked\/marked\.min\.js"><\/script>/i,
        '<script src="./static/vendor/marked.min.js"></script>'
    );
}
if (hasDomPurify) {
    html = html.replace(
        /<script\s+src="https:\/\/cdn\.jsdelivr\.net\/npm\/dompurify@[^"]+\/dist\/purify\.min\.js"><\/script>/i,
        '<script src="./static/vendor/purify.min.js"></script>'
    );
}

// Inject web app manifest link if not already present
if (!html.includes("manifest.json")) {
    html = html.replace(
        "</head>",
        '    <link rel="manifest" href="./manifest.json">\n</head>'
    );
}

fs.writeFileSync(path.join(wwwDir, "index.html"), html, "utf8");

// 5. Generate SVG app icon & web manifest in www/
const iconSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0d9488"/>
      <stop offset="100%" stop-color="#0f766e"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" rx="112" fill="url(#bg)"/>
  <path d="M256 124c-72.9 0-132 59.1-132 132s59.1 132 132 132 132-59.1 132-132-59.1-132-132-132zm0 232c-55.2 0-100-44.8-100-100s44.8-100 100-100 100 44.8 100 100-44.8 100-100 100z" fill="#ffffff" opacity="0.22"/>
  <path d="M232 172h48v60h60v48h-60v60h-48v-60h-60v-48h60z" fill="#ffffff"/>
</svg>
`;
fs.writeFileSync(path.join(wwwDir, "icon.svg"), iconSvg, "utf8");

const manifest = {
    name: "MediGuide AI",
    short_name: "MediGuide AI",
    description: "AI-Powered Medical Information & Safety Triage Assistant",
    start_url: "./index.html",
    display: "standalone",
    background_color: "#0d9488",
    theme_color: "#0d9488",
    icons: [
        {
            src: "./icon.svg",
            sizes: "any",
            type: "image/svg+xml",
            purpose: "any maskable"
        }
    ]
};
fs.writeFileSync(path.join(wwwDir, "manifest.json"), JSON.stringify(manifest, null, 2), "utf8");

console.log(
    `Built mobile bundle in www/ (fontawesome=${hasFontAwesome}, marked=${hasMarked}, dompurify=${hasDomPurify})`
);
