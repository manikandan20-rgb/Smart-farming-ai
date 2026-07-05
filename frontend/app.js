// AgriSmart AI Frontend Controller

// App State
let currentConversationId = "";
let attachedImageFile = null;
let attachSoilEnabled = false;

// Initialize on DOM Load
document.addEventListener("DOMContentLoaded", () => {
    startNewConversation();
    checkApiKeyStatus();
    loadMandiTicker();
    initializeDefaultLocationWeather();
    setupSchemeSearchListener();
});

// Generate a random UUID-like ID for conversations
function generateUUID() {
    return 'c_' + Math.random().toString(36).substr(2, 9);
}

// Start a clean conversation
function startNewConversation() {
    currentConversationId = generateUUID();
    const chatWindow = document.getElementById("chat-window");
    chatWindow.innerHTML = `
        <div id="chat-welcome" class="h-full flex flex-col items-center justify-center text-center px-6 max-w-md mx-auto space-y-4">
            <div class="h-16 w-16 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-brand-400 text-3xl">
                <i class="fa-solid fa-seedling"></i>
            </div>
            <div>
                <h3 class="font-semibold text-lg text-slate-200">Welcome to AgriSmart AI</h3>
                <p class="text-sm text-slate-400 mt-1">Ask questions about crop diseases, watering, fertilizer recommendations, crop suggestions, or market prices. Our agent orchestrator will route it to the right experts.</p>
            </div>
            <div class="grid grid-cols-2 gap-2 w-full pt-2">
                <button onclick="prefillQuery('My tomato leaves have brown spots and the soil is dry.')" class="text-left text-xs bg-slate-900/60 hover:bg-slate-800 border border-slate-800 rounded-lg p-2 text-slate-300 hover:text-white transition">
                    <span class="font-medium block text-brand-400"><i class="fa-solid fa-bug"></i> Spot & Soil Analysis</span>
                    tomato leaves have brown spots, soil is dry...
                </button>
                <button onclick="prefillQuery('I want to grow crops in Tamil Nadu in June. Recommend crops and government subsidies.')" class="text-left text-xs bg-slate-900/60 hover:bg-slate-800 border border-slate-800 rounded-lg p-2 text-slate-300 hover:text-white transition">
                    <span class="font-medium block text-amber-400"><i class="fa-solid fa-map-location-dot"></i> Crop & Schemes</span>
                    Tamil Nadu in June crop suggestions and schemes...
                </button>
            </div>
        </div>
    `;
    clearImageAttachment();
    clearSoilAttachment();
}

// Prefills text and activates appropriate tools automatically for UX
function prefillQuery(text) {
    document.getElementById("query-input").value = text;
    document.getElementById("query-input").focus();
}

// Settings modal toggles
function openSettings() {
    const modal = document.getElementById("settings-modal");
    modal.classList.add("modal-active");
}

function closeSettings() {
    const modal = document.getElementById("settings-modal");
    modal.classList.remove("modal-active");
}

// Check if Gemini Key is loaded on the server
async function checkApiKeyStatus() {
    const ping = document.getElementById("api-status-ping");
    const dot = document.getElementById("api-status-dot");
    const label = document.getElementById("api-status-text");

    try {
        const res = await fetch("/api/settings");
        const data = await res.json();
        
        if (data.has_key) {
            ping.className = "animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75";
            dot.className = "relative inline-flex rounded-full h-2 w-2 bg-emerald-500";
            label.innerText = "Gemini AI Connected";
            label.className = "text-emerald-400 font-medium";
        } else {
            ping.className = "animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75";
            dot.className = "relative inline-flex rounded-full h-2 w-2 bg-rose-500";
            label.innerText = "No API Key (Set now)";
            label.className = "text-rose-400 font-medium animate-pulse";
            openSettings(); // Prompt user immediately on load if key is missing
        }
    } catch (e) {
        logger.error("Failed to fetch settings status", e);
        label.innerText = "Server Offline";
    }
}

// Update API key settings form
async function handleSettingsSubmit(event) {
    event.preventDefault();
    const key = document.getElementById("key-input").value;
    
    try {
        const res = await fetch("/api/settings", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ gemini_api_key: key })
        });
        const data = await res.json();
        if (data.status === "success") {
            alert("API Key configuration updated successfully!");
            closeSettings();
            checkApiKeyStatus();
            // Re-build schemes indices if needed
            fetch("/api/schemes?q=pm").then(() => console.log("Schemes indexing completed"));
        } else {
            alert("Error: " + data.message);
        }
    } catch (e) {
        alert("Failed to submit settings API: " + e.message);
    }
}

// Mandi scrolling ticker
async function loadMandiTicker() {
    const ticker = document.getElementById("mandi-ticker");
    try {
        const res = await fetch("/api/market-prices");
        const items = await res.json();
        
        const feedString = items.map(item => {
            const icon = item.trend === "rising" ? "📈" : item.trend === "falling" ? "📉" : "➡️";
            const color = item.trend === "rising" ? "text-emerald-400" : item.trend === "falling" ? "text-rose-400" : "text-slate-400";
            return `<span class="mx-4">${item.crop} (${item.mandi}): <b class="${color}">${item.price}</b> <span class="text-[10px]">${icon} ${item.change}</span></span>`;
        }).join(" | ");
        
        ticker.innerHTML = feedString + " | " + feedString; // Double for seamless infinite scroll loop
    } catch (e) {
        ticker.innerHTML = "Failed to load commodity pricing feed.";
    }
}

// Geocode location search and fetch live weather
async function fetchWeather() {
    const locationInput = document.getElementById("weather-search-input").value;
    if (!locationInput) return;
    
    try {
        const geoUrl = `https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(locationInput)}&count=1&language=en&format=json`;
        const geoRes = await fetch(geoUrl);
        const geoData = await geoRes.json();
        
        if (!geoData.results || geoData.results.length === 0) {
            alert("Could not locate the input area. Check spelling.");
            return;
        }
        
        const res = geoData.results[0];
        updateWeatherUI(res.latitude, res.longitude, `${res.name}, ${res.admin1 || ''}`);
    } catch (e) {
        alert("Failed to locate position: " + e.message);
    }
}

// Set default weather values (e.g. Bangalore on load)
function initializeDefaultLocationWeather() {
    // Bengaluru defaults
    updateWeatherUI(12.9716, 77.5946, "Bengaluru, Karnataka");
    
    // Attempt browser location geocoding
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(position => {
            updateWeatherUI(position.coords.latitude, position.coords.longitude, "Your Location");
        }, error => {
            console.log("Browser geolocation permission declined/failed. Using defaults.");
        });
    }
}

// Fetch metrics and update Weather cards
async function updateWeatherUI(latitude, longitude, nameLabel) {
    try {
        const url = `https://api.open-meteo.com/v1/forecast?latitude=${latitude}&longitude=${longitude}&current=temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto`;
        const res = await fetch(url);
        const data = await res.json();
        
        const current = data.current;
        const daily = data.daily;
        
        // Update DOM
        document.getElementById("weather-temp").innerText = `${Math.round(current.temperature_2m)}°C`;
        document.getElementById("weather-temp-range").innerText = `Min ${Math.round(daily.temperature_2m_min[0])}°C | Max ${Math.round(daily.temperature_2m_max[0])}°C`;
        document.getElementById("weather-humidity").innerText = `${current.relative_humidity_2m}%`;
        document.getElementById("weather-rain-prob").innerText = `${daily.precipitation_probability_max[0]}%`;
        document.getElementById("weather-wind").innerText = `Wind: ${current.wind_speed_10m} km/h`;
        
        // Dynamic advice text based on metrics
        const advisory = document.getElementById("weather-advisory");
        const searchInput = document.getElementById("weather-search-input");
        searchInput.placeholder = nameLabel.split(',')[0];
        searchInput.value = "";
        
        const rainProb = daily.precipitation_probability_max[0];
        const temp = current.temperature_2m;
        
        if (rainProb > 60) {
            advisory.innerHTML = `🌧️ <b>Heavy rain alert (${rainProb}%)</b>. Postpone crop watering (irrigation) and skip scheduled chemical or fertilizer sprays to avoid product runoff. Protect harvested yield under shelter.`;
            advisory.parentElement.parentElement.className = "p-3 bg-rose-950/30 border border-rose-900/40 rounded-xl flex gap-3";
        } else if (temp > 35) {
            advisory.innerHTML = `☀️ <b>High thermal heat (${temp}°C)</b>. Increase drip irrigation cycles during early morning or late evening. High evaporation rates are present. Hold off on high-nitrogen fertilizers which stress plants.`;
            advisory.parentElement.parentElement.className = "p-3 bg-amber-950/30 border border-amber-900/40 rounded-xl flex gap-3";
        } else {
            advisory.innerHTML = `🌤️ <b>Favorable Conditions</b>. Weather is highly stable. Optimal window for crop fertilization, pesticide spraying, and crop sowing. Drip watering schedules can operate normally.`;
            advisory.parentElement.parentElement.className = "p-3 bg-sky-950/30 border border-sky-900/40 rounded-xl flex gap-3";
        }
    } catch (e) {
        console.error("Failed to render weather details", e);
    }
}

// Soil slide handles
function updateSoilLabel(param, value) {
    const suffix = param === "ph" ? "" : param === "moisture" ? "%" : " mg/kg";
    document.getElementById(`val-${param}`).innerText = `${value}${suffix}`;
}

// Attachment triggers
function toggleSoilAttachment() {
    attachSoilEnabled = !attachSoilEnabled;
    const btn = document.getElementById("soil-attach-btn");
    const badge = document.getElementById("soil-attachment-badge");
    const bar = document.getElementById("attachments-preview-bar");
    
    if (attachSoilEnabled) {
        btn.classList.add("text-emerald-400");
        badge.classList.remove("hidden");
        bar.classList.remove("hidden");
    } else {
        btn.classList.remove("text-emerald-400");
        badge.classList.add("hidden");
        if (document.getElementById("image-attachment-badge").classList.contains("hidden")) {
            bar.classList.add("hidden");
        }
    }
}

function clearSoilAttachment() {
    attachSoilEnabled = false;
    document.getElementById("soil-attach-btn").classList.remove("text-emerald-400");
    document.getElementById("soil-attachment-badge").classList.add("hidden");
    checkAttachmentsBar();
}

function attachSoilToChat() {
    if (!attachSoilEnabled) {
        toggleSoilAttachment();
    }
    alert("Soil parameters successfully attached to chat context! Send a message to run analysis.");
}

// Photo upload trigger for Leaf disease
function triggerImageUpload() {
    document.getElementById("image-input").click();
}

function handleImageSelected(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    attachedImageFile = file;
    const badge = document.getElementById("image-attachment-badge");
    const bar = document.getElementById("attachments-preview-bar");
    
    badge.classList.remove("hidden");
    bar.classList.remove("hidden");
}

function clearImageAttachment() {
    attachedImageFile = null;
    document.getElementById("image-input").value = "";
    document.getElementById("image-attachment-badge").classList.add("hidden");
    checkAttachmentsBar();
}

function checkAttachmentsBar() {
    const soilHidden = document.getElementById("soil-attachment-badge").classList.contains("hidden");
    const imgHidden = document.getElementById("image-attachment-badge").classList.contains("hidden");
    const bar = document.getElementById("attachments-preview-bar");
    
    if (soilHidden && imgHidden) {
        bar.classList.add("hidden");
    }
}

// Soil diagnostic direct run
async function runSoilDiagnostic() {
    const n = parseFloat(document.getElementById("input-n").value);
    const p = parseFloat(document.getElementById("input-p").value);
    const k = parseFloat(document.getElementById("input-k").value);
    const ph = parseFloat(document.getElementById("input-ph").value);
    const moisture = parseFloat(document.getElementById("input-moisture").value);
    
    const resultBox = document.getElementById("soil-result-box");
    const resultText = document.getElementById("soil-result-text");
    const scoreBadge = document.getElementById("soil-score-badge");
    
    resultBox.classList.remove("hidden");
    resultText.innerHTML = `<i class="fa-solid fa-spinner animate-spin"></i> Processing values in Soil Analyser Agent...`;
    
    try {
        const res = await fetch("/api/soil-analysis", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ nitrogen: n, phosphorus: p, potassium: k, ph: ph, moisture: moisture })
        });
        const data = await res.json();
        
        scoreBadge.innerText = `${data.health_score}/10`;
        if (data.health_score >= 7.5) {
            scoreBadge.className = "text-xs font-bold text-emerald-400 px-2 py-0.5 rounded-full bg-emerald-500/10";
        } else if (data.health_score >= 5.0) {
            scoreBadge.className = "text-xs font-bold text-amber-400 px-2 py-0.5 rounded-full bg-amber-500/10";
        } else {
            scoreBadge.className = "text-xs font-bold text-rose-400 px-2 py-0.5 rounded-full bg-rose-500/10";
        }
        
        resultText.innerHTML = parseMarkdown(data.recommendations[0]);
    } catch (e) {
        resultText.innerText = "Error running soil diagnostics: " + e.message;
    }
}

// Scheme searching
async function searchSchemes() {
    const query = document.getElementById("scheme-search-input").value;
    if (!query) return;
    
    const resultsContainer = document.getElementById("scheme-results");
    resultsContainer.innerHTML = `<div class="text-xs text-slate-400 p-2 text-center"><i class="fa-solid fa-spinner animate-spin"></i> Running semantic search...</div>`;
    
    try {
        const res = await fetch(`/api/schemes?q=${encodeURIComponent(query)}`);
        const items = await res.json();
        
        if (items.length === 0) {
            resultsContainer.innerHTML = `<div class="text-xs text-slate-500 p-4 text-center">No scheme match found. Try other tags.</div>`;
            return;
        }
        
        resultsContainer.innerHTML = items.map(item => `
            <div class="p-3 bg-slate-950 border border-slate-800 rounded-xl space-y-1 hover:border-amber-500/40 transition duration-200">
                <div class="flex items-center justify-between">
                    <h4 class="text-xs font-semibold text-slate-200">${item.title}</h4>
                    <span class="text-[8px] bg-amber-500/10 text-amber-500 border border-amber-800/40 px-1.5 py-0.5 rounded shrink-0">Matching Subvention</span>
                </div>
                <p class="text-[10px] text-slate-400 leading-normal">${item.description}</p>
                <div class="text-[9px] text-slate-500 pt-1 flex flex-col gap-0.5 border-t border-slate-900 mt-1">
                    <span><b>Benefits:</b> ${item.benefits}</span>
                    <span><b>Eligibility:</b> ${item.eligibility}</span>
                </div>
            </div>
        `).join("");
    } catch (e) {
        resultsContainer.innerHTML = `<div class="text-xs text-rose-400 p-2 text-center">RAG Search error: ${e.message}</div>`;
    }
}

function setupSchemeSearchListener() {
    const input = document.getElementById("scheme-search-input");
    input.addEventListener("keypress", (e) => {
        if (e.key === "Enter") {
            searchSchemes();
        }
    });
}

// Markdown parser
function parseMarkdown(text) {
    if (!text) return "";
    let html = text;
    // Replace headings
    html = html.replace(/^### (.*$)/gim, '<h3 class="text-sm font-semibold border-b border-slate-800 pb-1 mt-3 mb-2 text-slate-200">$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2 class="text-base font-bold text-slate-200 mt-4 mb-2">$1</h2>');
    html = html.replace(/^# (.*$)/gim, '<h1 class="text-lg font-black text-slate-100 mt-4 mb-3">$1</h1>');
    // Replace bold
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    // Replace inline code
    html = html.replace(/`(.*?)`/g, '<code class="bg-slate-950 px-1 py-0.5 rounded text-rose-400 font-mono text-[11px]">$1</code>');
    // Replace blockquotes
    html = html.replace(/^\s*>\s*(.*$)/gim, '<blockquote class="border-l-2 border-brand-500 pl-3 my-2 text-slate-400 italic bg-slate-950/20 py-1 pr-1">$1</blockquote>');
    
    // Replace lists
    const lines = html.split('\n');
    let inList = false;
    for (let i = 0; i < lines.length; i++) {
        let line = lines[i].trim();
        if (line.startsWith('* ') || line.startsWith('- ')) {
            let content = line.substring(2);
            if (!inList) {
                lines[i] = '<ul class="list-disc pl-5 space-y-1 my-2 text-slate-300 text-xs">' + '<li>' + content + '</li>';
                inList = true;
            } else {
                lines[i] = '<li>' + content + '</li>';
            }
        } else {
            if (inList) {
                lines[i-1] = lines[i-1] + '</ul>';
                inList = false;
            }
        }
    }
    if (inList) {
        lines[lines.length-1] = lines[lines.length-1] + '</ul>';
    }
    html = lines.join('\n');
    // Replace double line breaks
    html = html.replace(/\n/g, '<br>');
    return html;
}

// Submitting query in Chat window
async function handleChatSubmit(event) {
    event.preventDefault();
    const queryInput = document.getElementById("query-input");
    const queryText = queryInput.value.trim();
    if (!queryText) return;

    // Clear welcoming message if first query
    const welcome = document.getElementById("chat-welcome");
    if (welcome) welcome.remove();

    const chatWindow = document.getElementById("chat-window");

    // Add user message to screen
    let imageSrc = "";
    if (attachedImageFile) {
        imageSrc = URL.createObjectURL(attachedImageFile);
    }
    
    const userMessageHtml = `
        <div class="flex flex-col items-end space-y-1">
            <div class="bg-brand-600/90 text-white rounded-2xl rounded-tr-sm px-4 py-2.5 max-w-[85%] text-sm shadow-md">
                ${queryText}
                ${imageSrc ? `<div class="mt-2 rounded-lg overflow-hidden border border-brand-700 max-h-48 max-w-full"><img src="${imageSrc}" class="w-full h-auto object-cover"></div>` : ""}
            </div>
            <span class="text-[10px] text-slate-500 mr-1.5"><i class="fa-solid fa-user text-[8px]"></i> Farmer</span>
        </div>
    `;
    chatWindow.insertAdjacentHTML("beforeend", userMessageHtml);
    chatWindow.scrollTop = chatWindow.scrollHeight;
    
    // Store reference variables
    const activeSoilParams = attachSoilEnabled ? {
        nitrogen: parseFloat(document.getElementById("input-n").value),
        phosphorus: parseFloat(document.getElementById("input-p").value),
        potassium: parseFloat(document.getElementById("input-k").value),
        ph: parseFloat(document.getElementById("input-ph").value),
        moisture: parseFloat(document.getElementById("input-moisture").value)
    } : null;
    
    const activeImageFile = attachedImageFile;
    const resolvedWeatherLocation = document.getElementById("weather-search-input").placeholder || "Bangalore, India";

    // Clear inputs and attachments status immediately
    queryInput.value = "";
    clearImageAttachment();
    clearSoilAttachment();

    // Spawn agent processing bubble (with animated loading states)
    const assistantMsgId = "asst_" + Date.now();
    const loadingHtml = `
        <div id="${assistantMsgId}" class="space-y-3">
            <div class="flex gap-2">
                <div class="h-6 w-6 rounded bg-emerald-500/10 border border-emerald-500/20 text-brand-400 flex items-center justify-center shrink-0 mt-0.5 text-xs">
                    <i class="fa-solid fa-leaf"></i>
                </div>
                <div class="bg-slate-900/60 border border-slate-800 rounded-2xl rounded-tl-sm px-4 py-3 max-w-[85%] text-sm shadow-sm space-y-2">
                    <div id="${assistantMsgId}-text" class="text-slate-300 flex items-center gap-1.5 text-xs italic">
                        <i class="fa-solid fa-circle-notch animate-spin text-brand-400"></i> Agent Orchestrator intent routing in progress...
                    </div>
                </div>
            </div>
        </div>
    `;
    chatWindow.insertAdjacentHTML("beforeend", loadingHtml);
    chatWindow.scrollTop = chatWindow.scrollHeight;

    // Prepare API Multi-part request
    const formData = new FormData();
    formData.append("query", queryText);
    formData.append("conversation_id", currentConversationId);
    formData.append("location", resolvedWeatherLocation);
    
    if (activeSoilParams) {
        formData.append("nitrogen", activeSoilParams.nitrogen);
        formData.append("phosphorus", activeSoilParams.phosphorus);
        formData.append("potassium", activeSoilParams.potassium);
        formData.append("ph", activeSoilParams.ph);
        formData.append("moisture", activeSoilParams.moisture);
    }
    
    if (activeImageFile) {
        formData.append("image", activeImageFile);
    }

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            body: formData
        });
        const data = await res.json();
        
        // Success: Render final answer and logs path
        const assistantTextDiv = document.getElementById(`${assistantMsgId}-text`);
        assistantTextDiv.className = "prose-custom text-slate-300 text-sm";
        assistantTextDiv.innerHTML = parseMarkdown(data.response);
        
        // Add step-by-step collapse logs
        const logsHtml = generateLogsHtml(data.agent_logs, assistantMsgId);
        document.getElementById(assistantMsgId).insertAdjacentHTML("beforeend", logsHtml);
        chatWindow.scrollTop = chatWindow.scrollHeight;
        
    } catch (e) {
        // Failed
        const assistantTextDiv = document.getElementById(`${assistantMsgId}-text`);
        assistantTextDiv.className = "text-rose-400 text-xs font-semibold";
        assistantTextDiv.innerHTML = `⚠️ Pipeline execution failed: ${e.message}. Make sure the backend server run.py is active.`;
    }
}

// Generate HTML trace logs code block
function generateLogsHtml(logs, id) {
    if (!logs || logs.length === 0) return "";
    
    const traceId = `trace_${id}`;
    const logItemsHtml = logs.map(log => {
        let icon = "fa-solid fa-circle text-[8px] text-slate-500 mt-1.5";
        let color = "text-slate-400";
        
        if (log.status === "success") {
            icon = "fa-solid fa-circle-check text-emerald-400 mt-1";
            color = "text-slate-300";
        } else if (log.status === "error") {
            icon = "fa-solid fa-circle-xmark text-rose-400 mt-1";
            color = "text-rose-300 font-medium";
        } else if (log.status === "running") {
            icon = "fa-solid fa-circle-notch animate-spin text-sky-400 mt-1";
            color = "text-sky-300";
        } else if (log.status === "routing") {
            icon = "fa-solid fa-network-wired text-amber-400 mt-1";
            color = "text-amber-300";
        }
        
        return `
            <div class="flex gap-2 text-xs leading-normal">
                <i class="${icon} shrink-0 text-[10px]"></i>
                <div class="flex-1">
                    <span class="font-medium text-slate-200 block text-[10px] uppercase tracking-wide opacity-80">${log.agent}</span>
                    <p class="${color} text-[11px] mt-0.5">${log.message}</p>
                </div>
            </div>
        `;
    }).join("");

    return `
        <!-- Expandable Logs Drawer -->
        <div class="ml-8 border border-slate-800/80 rounded-xl overflow-hidden bg-slate-950/40">
            <button onclick="toggleLogs('${traceId}')" class="w-full flex items-center justify-between px-3 py-1.5 bg-slate-900/30 text-[10px] font-semibold text-slate-400 hover:text-slate-300 transition select-none">
                <span><i class="fa-solid fa-network-wired text-brand-400"></i> AGENT DECISION WORKFLOW LOGS</span>
                <i id="${traceId}-arrow" class="fa-solid fa-chevron-down transform transition-transform duration-200"></i>
            </button>
            <div id="${traceId}" class="hidden p-3 border-t border-slate-900/60 space-y-2.5 max-h-48 overflow-y-auto">
                ${logItemsHtml}
            </div>
        </div>
    `;
}

// Collapsible logic
function toggleLogs(traceId) {
    const el = document.getElementById(traceId);
    const arrow = document.getElementById(`${traceId}-arrow`);
    const isHidden = el.classList.contains("hidden");
    
    if (isHidden) {
        el.classList.remove("hidden");
        arrow.style.transform = "rotate(180deg)";
    } else {
        el.classList.add("hidden");
        arrow.style.transform = "rotate(0deg)";
    }
}
