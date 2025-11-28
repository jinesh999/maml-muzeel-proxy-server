// static/js/script.js (CRITICAL FIX: Form Submission Interception Added)
// Frontend logic: open URL (proxy + optimize), poll system status, list tabs, logs.

(function(){
    const openBtn = document.getElementById("openBtn");
    const urlInput = document.getElementById("urlInput");
    const optFrame = document.getElementById("optFrame");
    const origFrame = document.getElementById("origFrame");
    const cpuVal = document.getElementById("cpuVal");
    const ramVal = document.getElementById("ramVal");
    const listTabsBtn = document.getElementById("listTabs");
    const tabsList = document.getElementById("tabsList");
    const loadLogs = document.getElementById("loadLogs");
    const logsArea = document.getElementById("logsArea");
    const loadTimeDisplay = document.getElementById("loadTimeDisplay");

    async function xhrJSON(path, opts) {
        const res = await fetch(path, opts || {});
        return await res.json();
    }

    // --- P17/P1/P3/P4: Optimization and Proxy Load (REFACTORED) ---
    async function openUrl(urlToOpen) {
        const url = urlToOpen || urlInput.value.trim();
        if (!url) return alert("Enter URL to Optimize");

        urlInput.value = url;
        loadTimeDisplay.textContent = "Loading...";

        // 1. Fetch optimized HTML via /optimize endpoint
        const optResp = await fetch("/optimize?url=" + encodeURIComponent(url));
        const optJson = await optResp.json();
        
        const originalUrl = optJson.original_url || url;

        // Display Optimized Content (P3/P4)
        if (optJson.optimized_html) {
            optFrame.srcdoc = optJson.optimized_html;
            optFrame.onload = function() {
                logPerformanceMetrics(optFrame, originalUrl, "Optimized");
                
                // ***** CRITICAL FIX: Add client-side link and FORM interception *****
                addIframeInterception(optFrame, originalUrl); 
            };
        } else {
            optFrame.srcdoc = "<pre>Optimization failed: " + (optJson.error || "unknown") + "</pre>";
        }

        // 2. Load Original Page (P17 Proxy)
        origFrame.src = "/proxy_fetch/" + encodeURIComponent(originalUrl);

        origFrame.onload = function() {
            logPerformanceMetrics(origFrame, originalUrl, "Original (Proxied)");
        };
    }

    openBtn.onclick = () => openUrl();
    urlInput.onkeydown = function(e){ if (e.key === "Enter") openUrl(); };

    // --- P17: CRITICAL LINK AND FORM INTERCEPTION LOGIC (UPDATED) ---
    function addIframeInterception(iframe, originalUrl) {
        try {
            const doc = iframe.contentWindow.document;

            // Helper to get the absolute base URL of the content for relative path resolution
            const baseUrl = originalUrl.split('?')[0].split('#')[0];

            // --- 1. Link Click Interception (P17) ---
            // 'true' for capture phase to beat Google's JS
            doc.body.addEventListener('click', function(e) {
                let targetLink = e.target.closest('a');
                
                if (targetLink && targetLink.href) {
                    
                    e.preventDefault(); // Default navigation stop
                    e.stopPropagation(); // Stop Google's JS from getting the event

                    let targetUrl = targetLink.href;

                    // Decode /proxy_fetch path if necessary (to get the real URL for re-optimization)
                    if (targetUrl.startsWith(window.location.origin) && targetUrl.includes("/proxy_fetch/")) {
                        const parts = targetUrl.split('/proxy_fetch/');
                        if (parts.length > 1) {
                            // Extract the encoded URL and decode it
                            targetUrl = decodeURIComponent(parts[1]); 
                        }
                    }
                    
                    console.log(`[P17 Click Intercept] Navigating to: ${targetUrl}`);
                    openUrl(targetUrl);
                }
            }, true); 

            // --- 2. Form Submission Interception (CRITICAL FOR GOOGLE SEARCH BOX) ---
            doc.body.addEventListener('submit', function(e) {
                const form = e.target.closest('form');
                
                if (form) {
                    e.preventDefault(); 
                    e.stopPropagation();

                    // Manually construct the new URL from form action and data
                    const formData = new FormData(form);
                    const queryParams = new URLSearchParams(formData).toString();
                    
                    // Resolve relative form action (like '/search') to an absolute URL (like 'https://www.google.com/search')
                    const formAction = form.action.startsWith('http') ? form.action : new URL(form.action, baseUrl).href;
                    
                    let targetUrl = formAction;
                    
                    // Add query parameters
                    if (queryParams) {
                        targetUrl = formAction + (formAction.includes('?') ? '&' : '?') + queryParams;
                    }
                    
                    console.log(`[P17 Submit Intercept] Form submitted. Navigating to: ${targetUrl}`);
                    openUrl(targetUrl);
                }
            }, true); // Use capture phase for forms too

        } catch (e) {
            console.error("P17 Interception Setup Failed (Likely srcdoc cross-origin issue, but core logic should run):", e);
        }
    }

    // --- P2 / Feature 1 Logging Logic (NO CHANGE) ---
    function logPerformanceMetrics(iframe, url, type) {
        try {
            const performance = iframe.contentWindow.performance;
            if (performance && performance.timing) {
                const loadTime = performance.timing.loadEventEnd - performance.timing.navigationStart;
                
                const fcpEntry = performance.getEntriesByType('paint')
                                             .find(entry => entry.name === 'first-contentful-paint');
                const fcpTime = fcpEntry ? fcpEntry.startTime : 'N/A';

                if (type.includes("Optimized")) {
                     loadTimeDisplay.innerHTML = `**${type} Metrics:** Load: ${(loadTime / 1000).toFixed(2)}s | FCP: ${fcpTime !== 'N/A' ? (fcpTime / 1000).toFixed(2) + 's' : 'N/A'}`;
                }

                fetch("/log_metrics", {
                    method: "POST",
                    headers: {"content-type":"application/json"},
                    body: JSON.stringify({ 
                        event: "page_load_complete", 
                        url: url,
                        type: type,
                        load_time_ms: loadTime,
                        fcp_ms: fcpTime,
                        ts: Date.now() 
                    })
                });

            } else {
                if (type.includes("Optimized")) {
                     loadTimeDisplay.textContent = 'Optimized Load: Cannot measure performance (Cross-Origin or srcdoc)';
                }
            }
        } catch (e) {
             console.error(`Performance measurement failed for ${type}:`, e);
             if (type.includes("Optimized")) {
                 loadTimeDisplay.textContent = 'Optimized Load: Performance measurement blocked.';
             }
        }
    }

    // --- P8 / Feature 4: Real-Time System Status Update (NO CHANGE) ---
    async function refreshSystem() {
        try {
            const s = await xhrJSON("/system-status");
            const ramPercent = s.ram_percent.toFixed(1) + "%";
            cpuVal.textContent = s.cpu_percent.toFixed(1) + "%";
            ramVal.textContent = ramPercent;
            
            const ramMeterDiv = ramVal.closest('.meter');
            ramMeterDiv.className = 'meter';
            if (s.ram_percent > 85) {
                ramMeterDiv.classList.add('status-red');
            } else if (s.ram_percent > 65) {
                ramMeterDiv.classList.add('status-orange');
            } else {
                ramMeterDiv.classList.add('status-green');
            }

        } catch (e) {
            cpuVal.textContent = "--%";
            ramVal.textContent = "--%";
            console.error("System Status Error:", e);
        }
    }

    // Poll system status every 2 seconds (Continuous Updation - Feature 4)
    setInterval(refreshSystem, 2000);
    refreshSystem();

    // --- P9 / Feature 3: Proactive Tab Manager (NO CHANGE) ---
    listTabsBtn.onclick = async function(){
        tabsList.textContent = "Listing heavy browser processes (>200MB)...";
        try {
            const res = await xhrJSON("/tabs/list");
            if (res.length === 0) {
                tabsList.innerHTML = "<div class='status-green'>No heavy browser procs found.</div>";
            } else {
                tabsList.innerHTML = res.map(p => `
                    <div class="tab-item">
                        <span class="tab-detail">PID:${p.pid} ${p.name}</span>
                        <span class="tab-mem">${p.mem_mb.toFixed(1)} MB</span> 
                        <button onclick="killProc(${p.pid})" class="kill-btn">Kill</button>
                    </div>
                `).join("");
            }
        } catch (e) {
            tabsList.textContent = "Error listing tabs";
        }
    };

    window.killProc = async function(pid){
        if (!confirm("P9 Warning: This will close the entire browser application/process with PID " + pid + " (all its tabs). Proceed?")) return;
        
        const res = await fetch("/tabs/kill", { method: "POST", headers: {"content-type":"application/json"}, body: JSON.stringify({pid})});
        const j = await res.json();
        alert("P9 Kill Result: " + (j.ok ? "Success" : "Failed"));
        listTabsBtn.click();
    };

    // --- P2: Log Display (NO CHANGE) ---
    loadLogs.onclick = async function(){
        logsArea.textContent = "Loading...";
        try {
            const j = await xhrJSON("/logs");
            const recentLogs = j.slice(-10).map(log => {
                const type = log.type;
                const ts = new Date(log.time * 1000).toLocaleTimeString();
                
                if (type === 'optimize' && log.stats) {
                    return `[${ts}] OPTIMIZE ${log.url}: Level ${log.stats.decision.level} (MAML:${log.stats.decision.maml}, Muzeel:${log.stats.decision.muzeel})`;
                } else if (type === 'metrics' && log.system_snapshot) {
                    return `[${ts}] METRICS ${log.url} (${log.client_metrics.type}): CPU ${log.system_snapshot.cpu_percent.toFixed(1)}%, RAM ${log.system_snapshot.ram_percent.toFixed(1)}%`;
                }
                return `[${ts}] ${type}: ${JSON.stringify(log)}`;
            }).join('\n');
            
            logsArea.textContent = "--- RECENT LOGS ---\n" + recentLogs;
        } catch (e) {
            logsArea.textContent = "Failed to load logs";
        }
    };

})();