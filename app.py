import os
from functools import wraps
from urllib.parse import urlparse
from flask import Flask, jsonify, request, render_template, session, redirect, url_for
from simulator import VirtualFileSystem, RansomwareSimulator
from ml_engine import RansomwareDetector

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = 'ransom_shield_secure_key_2026'

# Initialize components
vfs = VirtualFileSystem()
simulator = RansomwareSimulator(vfs)
detector = RansomwareDetector(simulator)

# In-memory user database
USERS = {
    "admin": "password123"
}

# Authentication Decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({"status": "error", "message": "Authentication required"}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
@login_required
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.json or {}
        username = data.get('username')
        password = data.get('password')
        
        if username in USERS and USERS[username] == password:
            session['logged_in'] = True
            session['username'] = username
            return jsonify({"status": "success"})
        else:
            return jsonify({"status": "error", "message": "Invalid security credentials"}), 401
            
    if session.get('logged_in'):
        return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/register', methods=['POST'])
def register():
    data = request.json or {}
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    
    if not username or not password:
        return jsonify({"status": "error", "message": "Username and password are required"}), 400
        
    if username in USERS:
        return jsonify({"status": "error", "message": "Username already exists"}), 400
        
    USERS[username] = password
    session['logged_in'] = True
    session['username'] = username
    return jsonify({"status": "success"})

@app.route('/logout', methods=['GET', 'POST'])
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/api/status', methods=['GET'])
@login_required
def get_status():
    return jsonify({
        "threat_score": detector.threat_score,
        "threat_status": detector.threat_status,
        "blocked_process": detector.blocked_process,
        "blocked_reason": detector.blocked_reason,
        "simulation_state": simulator.active_simulation,
        "config": detector.config
    })

@app.route('/api/files', methods=['GET'])
@login_required
def get_files():
    return jsonify(vfs.get_all_files())

@app.route('/api/logs', methods=['GET'])
@login_required
def get_logs():
    return jsonify(simulator.get_logs())

@app.route('/api/processes', methods=['GET'])
@login_required
def get_processes():
    return jsonify(simulator.get_processes())

@app.route('/api/metrics_history', methods=['GET'])
@login_required
def get_metrics_history():
    return jsonify(detector.metrics_history)

@app.route('/api/configure', methods=['POST'])
@login_required
def configure():
    data = request.json or {}
    detector.update_config(data)
    return jsonify({"status": "success", "config": detector.config})

@app.route('/api/simulate/start', methods=['POST'])
@login_required
def start_simulate():
    data = request.json or {}
    sim_type = data.get("type", "normal")
    if sim_type not in ["normal", "attack"]:
        return jsonify({"status": "error", "message": "Invalid simulation type"}), 400
    
    simulator.start_simulation(sim_type)
    return jsonify({"status": "success", "simulation_state": simulator.active_simulation})

@app.route('/api/simulate/stop', methods=['POST'])
@login_required
def stop_simulate():
    simulator.stop_simulation()
    return jsonify({"status": "success", "simulation_state": simulator.active_simulation})

@app.route('/api/action/restore', methods=['POST'])
@login_required
def restore_files():
    count = vfs.restore_from_backup()
    simulator.log_event(
        "SYSTEM", 
        "admin_console", 
        "MANUAL_SHADOW_RESTORE", 
        f"Restored {count} files from backup snapshot", 
        0.0, 
        "ALLOWED"
    )
    # Reset warning status if restored
    if detector.threat_status == "WARNING":
        detector.threat_status = "SECURE"
        detector.threat_score = 0.0
    return jsonify({"status": "success", "restored_count": count})

@app.route('/api/action/kill', methods=['POST'])
@login_required
def kill_process():
    data = request.json or {}
    pid = str(data.get("pid", ""))
    success = simulator.kill_process(pid)
    if success:
        return jsonify({"status": "success", "pid": pid})
    return jsonify({"status": "error", "message": "Process not found"}), 404

@app.route('/api/action/reset', methods=['POST'])
@login_required
def reset_all():
    simulator.stop_simulation()
    vfs.reset()
    detector.reset_threat_state()
    simulator.logs.clear()
    simulator.log_event("SYSTEM", "kernel", "SYSTEM_START", "Ransomware filter driver active", 0.0, "ALLOWED")
    return jsonify({"status": "success"})

@app.route('/api/scan/url', methods=['POST'])
@login_required
def scan_url():
    data = request.json or {}
    url = data.get('url', '').strip()
    
    if not url:
        return jsonify({"status": "error", "message": "URL parameter is missing or empty"}), 400
        
    try:
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path.split('/')[0]
        path = parsed.path
        
        # Check patterns for Threat Risk Calculation
        malicious_keywords = ['ransom', 'wannacry', 'crypt', 'lock', 'pay', 'c2', 'malicious', 'onion', 'bitcoin']
        suspicious_extensions = ['.exe', '.bin', '.sh', '.scr', '.vbs', '.js']
        
        score = 5.0
        classification = "Safe / Trusted Domain"
        mitre_mapping = "-"
        recommendation = "No response action required. Domain clean."
        
        domain_lower = domain.lower()
        path_lower = path.lower()
        
        # Keyword matches
        triggered_keywords = [k for k in malicious_keywords if k in domain_lower or k in path_lower]
        triggered_extensions = [e for e in suspicious_extensions if path_lower.endswith(e)]
        
        if triggered_keywords or '.onion' in domain_lower:
            score = 92.5
            classification = "Ransomware C2 Server"
            mitre_mapping = "T1102 (Web Service C2), T1583.003 (Acquire Infrastructure: Domains)"
            recommendation = "CRITICAL: Block IP at firewall. Flag DNS queries. Isolate internal systems interacting with this host."
        elif triggered_extensions:
            score = 78.0
            classification = "Malicious Payload Distribution"
            mitre_mapping = "T1566 (Phishing), T1204 (User Execution)"
            recommendation = "HIGH: Block payload download path. Run endpoint scanner on hosts querying this URL."
        elif not url.startswith('https://') and (parsed.query or len(url) > 60):
            score = 45.0
            classification = "Suspicious / Low Reputation Host"
            mitre_mapping = "T1204.001 (User Execution: Malicious Link)"
            recommendation = "MEDIUM: Monitor traffic from this domain. Ensure SSL verification filters are active."
            
        return jsonify({
            "status": "success",
            "url": url,
            "domain": domain,
            "threat_score": score,
            "classification": classification,
            "mitre_mapping": mitre_mapping,
            "recommendation": recommendation
        })
    except Exception as e:
        return jsonify({"status": "error", "message": f"Parse error: {str(e)}"}), 500

# Add dynamic template route fallback if template directory is empty or needs index
@app.before_request
def make_sure_templates_exist():
    # Make sure target directories exist
    os.makedirs(os.path.join(app.root_path, 'templates'), exist_ok=True)
    os.makedirs(os.path.join(app.root_path, 'static', 'css'), exist_ok=True)
    os.makedirs(os.path.join(app.root_path, 'static', 'js'), exist_ok=True)

if __name__ == '__main__':
    # Initialize some logs
    simulator.log_event("SYSTEM", "kernel", "SYSTEM_START", "Ransomware filter driver active", 0.0, "ALLOWED")
    app.run(host='0.0.0.0', port=5050, debug=True)

