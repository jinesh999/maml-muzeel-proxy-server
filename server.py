# server.py (Advance Version)
import os, logging, json, time, urllib.parse
from flask import Flask, request, jsonify, render_template, abort, Response, redirect, url_for
from optimizer import MuzeelEngine, MAMLTranslator
from utils import TrafficAnalyzer, PredictiveOptimizer, ThemeScheduler, SystemMonitor, ProactiveTabManager, ProxyRewriter

# set up logging (P2)
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("server")

app = Flask(__name__, template_folder="templates", static_folder="static")

# Initialize components (P1, P5, P7, P8, P9, P17, P3, P4)
traffic = TrafficAnalyzer()
predictor = PredictiveOptimizer()
theme = ThemeScheduler()
monitor = SystemMonitor()
tabs = ProactiveTabManager() # P9 component
proxy = ProxyRewriter(proxy_base="http://127.0.0.1:5000")
muzeel = MuzeelEngine()
maml = MAMLTranslator()

# simple local logs fallback (P2)
LOGFILE = "opt_logs.json"
def append_log(entry: dict):
    # (P2) Logging logic remains the same.
    try:
        if os.path.exists(LOGFILE):
            with open(LOGFILE, "r+", encoding="utf-8") as f:
                try:
                    f.seek(0)
                    data = json.load(f)
                except (json.JSONDecodeError, FileNotFoundError):
                    data = []
                data.append(entry)
                f.seek(0)
                f.truncate(0)
                json.dump(data, f, indent=2)
        else:
            with open(LOGFILE, "w", encoding="utf-8") as f:
                json.dump([entry], f, indent=2)
    except Exception:
        logger.exception("writing log failed")

@app.route("/")
def index():
    theme_name = theme.current_theme() # P7
    return render_template("index.html", theme=theme_name)

# --- P8/P2: Monitoring Endpoints ---
@app.route("/system-status")
def system_status():
    snap = monitor.snapshot() # P8
    return jsonify(snap)

@app.route("/logs")
def get_logs():
    # P2: returns logs
    if os.path.exists(LOGFILE):
        with open(LOGFILE, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except Exception:
                data = []
        return jsonify(data)
    return jsonify([])

# --- P17: Reverse Proxy Core ---
@app.route("/proxy_fetch")
@app.route("/proxy_fetch/<path:proxy_path>")
def proxy_fetch(proxy_path=None):
    # This endpoint is primarily for fetching non-HTML assets (CSS, JS, images)
    # The initial page load is done via /optimized to apply rewriting first.
    
    # URL extraction: Can be in query string (original load) or path (rewritten assets)
    if 'url' in request.args:
        url = request.args.get("url")
    elif proxy_path:
        # P17: This handles the rewritten assets path
        # Example: /proxy_fetch/http://example.com/asset.js
        url = proxy_path
        
    if not url:
        # Fallback to a safe error page
        return Response("<pre>400 Bad Request: Missing URL parameter.</pre>", status=400)
    
    # Ensure URL has a scheme for requests.get
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    try:
        # P17: Fetch the content (HTML, CSS, Image, etc.)
        html, ctype, content = proxy.fetch_raw(url) # Updated fetch method
        
        # P17 Rewriting for HTML content (links/assets point back to /proxy_fetch)
        if 'text/html' in ctype:
            rewritten_html = proxy.rewrite(url, content.decode('utf-8'))
            traffic.record_request(url) # P10
            return Response(rewritten_html, content_type="text/html; charset=utf-8")
        
        # P17 Passthrough for assets (CSS, JS, Images, etc.)
        # We need to preserve the original content type
        traffic.record_request(url) # P10
        return Response(content, content_type=ctype)
        
    except Exception as e:
        logger.exception(f"P17 Proxy fetch error for {url}: {e}")
        return Response(f"<pre>Failed to fetch or proxy: {e}</pre>", content_type="text/html; charset=utf-8", status=502)


# --- P3/P4/P1: Optimization and Decision Engine ---
@app.route("/optimize")
def optimize():
    """
    Initial optimization request. Fetches, decides, optimizes (P1, P3, P4).
    """
    url = request.args.get("url")
    if not url:
        return jsonify({"error":"missing url"}), 400

    # Ensure URL is absolute for optimization/fetching
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url 
    
    try:
        traffic.record_request(url) # P10
        predictor.record(traffic.get_rate()) # P5
        rec_level = predictor.recommend_level() # P1 Decision
        
        # Decision Logic (P1)
        use_maml = rec_level >= 3
        use_muzeel = rec_level >= 2
        
        # 1. Fetch RAW HTML (P17 fetch_raw)
        raw_html_text, _, _ = proxy.fetch_raw(url)
        raw_html = raw_html_text.decode('utf-8')
        
        # 2. Apply Rewriting (P17) BEFORE Optimization
        rewritten_base_html = proxy.rewrite(url, raw_html)
        
        stats = {"url":url, "decision": {"maml": use_maml, "muzeel": use_muzeel, "level": rec_level}}
        opt_html = rewritten_base_html
        
        # 3. Apply Optimization (P3/P4) on the Rewritten HTML
        if use_muzeel:
            # P4: Muzeel Dead Code Elimination (Placeholder)
            opt_html, mu_stats = muzeel.analyze_and_prune(opt_html)
            stats["muzeel"] = mu_stats

        if use_maml:
            # P3: MAML Translation (Heavy optimization, re-translates from original content for best results)
            maml_json = maml.translate_to_maml(raw_html) 
            # Re-translate back to HTML for Iframe display
            opt_html = maml.translate_back_to_html(maml_json)
            stats["maml_objects"] = maml_json.count('"type"') # rough count

        # P2: Log optimization outcome
        append_log({"type":"optimize", "url":url, "time":time.time(), "stats": stats})
        
        # Send back the optimized and rewritten HTML for the iframe srcdoc
        return jsonify({"optimized_html": opt_html, "stats": stats, "original_url": url})
        
    except Exception as e:
        logger.exception("Optimize failed")
        return jsonify({"error": f"Optimization failed: {str(e)}", "original_url": url}), 500

# --- P9: Proactive Tab Manager Endpoints (Feature 3) ---
@app.route("/tabs/list")
def tabs_list():
    # P9: Lists processes
    heavy = tabs.list_heavy_browser_procs()
    return jsonify(heavy)

@app.route("/tabs/kill", methods=["POST"])
def tabs_kill():
    # P9: Kills selected process
    data = request.get_json(force=True, silent=True) or {}
    pid = data.get("pid")
    if not pid:
        return jsonify({"error":"missing pid"}), 400
    # Add a check: check if the process is 20 minutes idle (automatic closing logic)
    # Since the frontend gives the list, we assume the list criteria (memory > 200MB) is met.
    ok = tabs.kill_process(pid)
    append_log({"type":"kill", "pid": pid, "ok": ok, "time": time.time()})
    return jsonify({"ok": ok})

@app.route("/log_metrics", methods=["POST"])
def log_metrics():
    # P2: Captures FCP/Load Time (Feature 1) and links it with Feature 2 (System Snapshot)
    data = request.get_json(force=True, silent=True) or {}
    
    # Feature 2 Snapshot
    system_snap = monitor.snapshot()
    
    log_entry = {
        "type":"metrics",
        "url": data.get("url", "N/A"),
        "client_metrics": data,
        "system_snapshot": system_snap,
        "time": time.time()
    }
    append_log(log_entry)
    
    # P2 Log to Console (Enhanced visibility)
    logger.info("--------------------------------------------------")
    logger.info(f"P2 LOG: Client Metrics Received for {log_entry['url']}")
    logger.info(f"  Feature 1 (Client): Load Time={data.get('load_time_ms', 'N/A')}ms, FCP={data.get('fcp_ms', 'N/A')}ms")
    logger.info(f"  Feature 2 (System): CPU={system_snap['cpu_percent']}%, RAM={system_snap['ram_percent']}%")
    logger.info("--------------------------------------------------")
    
    return jsonify({"status":"ok"})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True, threaded=True) # Threaded for better performance