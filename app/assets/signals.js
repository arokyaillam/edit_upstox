
document.addEventListener("DOMContentLoaded", function() {
    // Wait for the element to exist
    const checkElement = setInterval(() => {
        const logDiv = document.getElementById("signal-stream-log");
        if (logDiv) {
            clearInterval(checkElement);
            startSignalStream(logDiv);
        }
    }, 500);
});

function startSignalStream(logDiv) {
    const protocol = window.location.protocol === "https:" ? "wss://" : "ws://";
    const wsUrl = protocol + window.location.host + "/ws/signals";
    
    console.log("🔌 Connecting to Signal Stream:", wsUrl);
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        console.log("✅ Connected to Signal Stream");
        const status = document.createElement("div");
        status.style.color = "#4caf50";
        status.innerHTML = "<strong>✅ Connected to Live Signal Stream</strong><hr>";
        logDiv.appendChild(status);
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log("📩 Signal Received:", data);
        
        // Create Signal Card
        const card = document.createElement("div");
        card.style.marginBottom = "10px";
        card.style.padding = "8px";
        card.style.borderLeft = "4px solid " + getSignalColor(data.signal);
        card.style.backgroundColor = "#2d2d2d";
        
        // Format Timestamp
        const time = new Date(data.timestamp).toLocaleTimeString();
        
        card.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <strong style="color: #fff;">${data.instrument_key}</strong>
                <span style="color: #888; font-size: 0.8em;">${time}</span>
            </div>
            <div style="color: ${getSignalColor(data.signal)}; font-weight: bold;">
                ${data.pattern} (${data.signal})
            </div>
            <div style="font-size: 0.85em; color: #ccc; margin-top: 4px;">
                Price: ${data.metrics.ltp} (${data.metrics.price_change_pct.toFixed(2)}%)<br>
                OI Chg: ${data.metrics.oi_change}<br>
                Vol Chg: ${data.metrics.volume_change}
            </div>
        `;
        
        // Prepend to show newest first
        logDiv.insertBefore(card, logDiv.firstChild);
    };

    ws.onclose = () => {
        console.log("⚠️ Signal Stream Disconnected. Reconnecting in 3s...");
        setTimeout(() => startSignalStream(logDiv), 3000);
    };
    
    ws.onerror = (error) => {
        console.error("❌ WebSocket Error:", error);
    };
}

function getSignalColor(signal) {
    if (signal === "BUY" || signal === "STRONG_BUY") return "#4caf50"; // Green
    if (signal === "SELL" || signal === "STRONG_SELL") return "#f44336"; // Red
    return "#ff9800"; // Orange
}
