import time
import random
import threading
import math
import uuid
from datetime import datetime

# Helper to calculate Shannon entropy
def calculate_entropy(text):
    if not text:
        return 0.0
    # Calculate character probabilities
    prob = [float(text.count(c)) / len(text) for c in set(text)]
    # Calculate Shannon entropy
    entropy = - sum([p * math.log2(p) for p in prob])
    return round(entropy, 4)

# Generate normal human-readable text
NORMAL_WORDS = [
    "confidential", "quarterly", "growth", "revenue", "strategy", "employee", 
    "database", "server", "access", "credentials", "development", "project", 
    "design", "deployment", "backup", "system", "security", "threat", "detection"
]

def generate_normal_text(length=200):
    words = [random.choice(NORMAL_WORDS) for _ in range(length // 8)]
    text = " ".join(words)
    return text[:length]

def generate_encrypted_text(length=200):
    # Characters that represent encrypted high-entropy data
    chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=!@#$%^&*()_+-=[]{}|;':\",./<>?\\"
    return "".join(random.choice(chars) for _ in range(length))

class VirtualFileSystem:
    def __init__(self):
        self.lock = threading.RLock()
        self.files = {}
        self.shadow_copies = {}  # Backup for restoration
        self.initialize_default_files()

    def initialize_default_files(self):
        default_files = [
            # Corporate folder
            ("corporate/q1_financial_report.xlsx", "Financial figures, balance sheets, quarterly profit margins, and projections.", False),
            ("corporate/employee_payroll_records.db", "SQLite database containing employee IDs, salaries, tax numbers, and bank details.", False),
            ("corporate/marketing_strategy_2026.docx", "Detailed marketing plan for next-gen software product launch and audience targeting.", False),
            # Documents folder
            ("documents/career_resume.pdf", "Work experience, educational qualifications, projects, skills, and contact details.", False),
            ("documents/daily_notes.txt", "Todo list, meeting minutes with engineering team, and project deadlines.", False),
            ("documents/house_rental_agreement.docx", "Standard lease contract with landlord including security deposit and monthly rent terms.", False),
            # Pictures
            ("pictures/family_vacation_2025.jpg", "Binary EXIF image data representing family holiday in Japan.", False),
            ("pictures/profile_headshot.png", "Professional PNG image for company directory and email account.", False),
            # Dev folder
            ("development/server.py", "import flask\napp = flask.Flask(__name__)\n@app.route('/')\ndef index(): return 'Running'", False),
            ("development/index.html", "<!DOCTYPE html><html><head><title>Dashboard</title></head><body><h1>Hello World</h1></body></html>", False),
            # Honeytokens (Secure folder)
            ("secure/honeytoken_passwords.xlsx", "ADMIN_PASSWORD=S3cur3P@ssw0rd!123; DB_PASSWORD=MySqlSecretKey2026;", True),
            ("secure/honeytoken_api_keys.conf", "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE; AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY;", True)
        ]

        for path, content, is_honeytoken in default_files:
            self.files[path] = {
                "path": path,
                "content": content,
                "entropy": calculate_entropy(content),
                "is_honeytoken": is_honeytoken,
                "status": "honeytoken" if is_honeytoken else "healthy",
                "last_modified": datetime.now().isoformat()
            }
            # Take shadow copy backup
            self.shadow_copies[path] = {
                "content": content,
                "path": path
            }

    def reset(self):
        with self.lock:
            self.files.clear()
            self.shadow_copies.clear()
            self.initialize_default_files()

    def get_all_files(self):
        with self.lock:
            return list(self.files.values())

    def update_file(self, path, new_content, is_rename=False, new_path=None):
        with self.lock:
            if path not in self.files:
                return None
            
            file_data = self.files[path]
            
            # Save backup snapshot if file is currently healthy and we are modifying/encrypting it
            if file_data["status"] == "healthy" and path not in self.shadow_copies:
                self.shadow_copies[path] = {
                    "content": file_data["content"],
                    "path": path
                }

            if is_rename and new_path:
                # Remove old file entry and insert new one
                del self.files[path]
                file_data["path"] = new_path
                file_data["content"] = new_content
                file_data["entropy"] = calculate_entropy(new_content)
                self.files[new_path] = file_data
            else:
                file_data["content"] = new_content
                file_data["entropy"] = calculate_entropy(new_content)
                file_data["last_modified"] = datetime.now().isoformat()

            return file_data

    def restore_from_backup(self):
        with self.lock:
            restored_count = 0
            # Recreate files that were deleted, renamed, or modified
            keys_to_delete = []
            for current_path, file_data in list(self.files.items()):
                # If file is encrypted (ends in .locked/.crypt or has encrypted status)
                if file_data["status"] == "encrypted" or current_path.endswith((".locked", ".crypt")):
                    # Find original file path in shadow copies
                    # Let's map it back
                    original_path = None
                    for orig_p in self.shadow_copies.keys():
                        # If the current encrypted file was renamed, trace it back
                        if orig_p.split('.')[0] in current_path:
                            original_path = orig_p
                            break
                    
                    if not original_path:
                        original_path = current_path
                    
                    keys_to_delete.append(current_path)
            
            # Remove encrypted files
            for k in keys_to_delete:
                if k in self.files:
                    del self.files[k]

            # Restore all files from shadow copies
            for orig_path, backup in self.shadow_copies.items():
                is_honey = "honeytoken" in orig_path
                self.files[orig_path] = {
                    "path": orig_path,
                    "content": backup["content"],
                    "entropy": calculate_entropy(backup["content"]),
                    "is_honeytoken": is_honey,
                    "status": "restored" if not is_honey else "honeytoken",
                    "last_modified": datetime.now().isoformat()
                }
                restored_count += 1
            
            return restored_count

class RansomwareSimulator:
    def __init__(self, vfs):
        self.vfs = vfs
        self.logs = []
        self.processes = {
            "4102": {"pid": "4102", "name": "systemd", "cpu": 0.2, "mem": 1.1, "io_rate": 0, "status": "running", "type": "system"},
            "5012": {"pid": "5012", "name": "finder.app", "cpu": 1.1, "mem": 3.4, "io_rate": 0, "status": "running", "type": "system"},
            "8821": {"pid": "8821", "name": "chrome", "cpu": 3.5, "mem": 12.8, "io_rate": 0, "status": "running", "type": "system"},
            "12903": {"pid": "12903", "name": "py_dev_compiler", "cpu": 0.0, "mem": 1.5, "io_rate": 0, "status": "idle", "type": "user"}
        }
        self.active_simulation = "idle"  # idle, normal, attack
        self.sim_thread = None
        self.stop_event = threading.Event()
        self.lock = threading.RLock()
        
        # Detection statistics and metrics for chart
        self.history = []
        self.ml_engine = None  # Will be set by app

    def log_event(self, pid, name, operation, path, entropy, status="ALLOWED"):
        event = {
            "timestamp": datetime.now().strftime("%H:%M:%S.%f")[:-3],
            "pid": pid,
            "name": name,
            "operation": operation,
            "path": path,
            "entropy": entropy,
            "status": status
        }
        with self.lock:
            self.logs.append(event)
            # Cap logs
            if len(self.logs) > 300:
                self.logs.pop(0)
        return event

    def get_logs(self):
        with self.lock:
            return list(self.logs)

    def get_processes(self):
        with self.lock:
            return list(self.processes.values())

    def start_simulation(self, sim_type):
        self.stop_simulation()
        self.stop_event.clear()
        self.active_simulation = sim_type
        
        if sim_type == "normal":
            # Add user compiler process
            with self.lock:
                self.processes["12903"]["status"] = "running"
                self.processes["12903"]["cpu"] = 4.2
                self.processes["12903"]["io_rate"] = 1
            self.sim_thread = threading.Thread(target=self._run_normal_simulation)
        elif sim_type == "attack":
            # Add malicious process
            with self.lock:
                self.processes["15432"] = {
                    "pid": "15432", 
                    "name": "wannacry_v3.exe", 
                    "cpu": 25.4, 
                    "mem": 8.2, 
                    "io_rate": 15, 
                    "status": "running", 
                    "type": "malicious"
                }
            self.sim_thread = threading.Thread(target=self._run_attack_simulation)
            
        self.sim_thread.daemon = True
        self.sim_thread.start()

    def stop_simulation(self):
        self.stop_event.set()
        if self.sim_thread and self.sim_thread.is_alive():
            self.sim_thread.join(timeout=1.0)
        self.active_simulation = "idle"
        with self.lock:
            if "12903" in self.processes:
                self.processes["12903"]["status"] = "idle"
                self.processes["12903"]["cpu"] = 0.0
                self.processes["12903"]["io_rate"] = 0

    def kill_process(self, pid):
        with self.lock:
            if pid in self.processes:
                self.processes[pid]["status"] = "terminated"
                self.processes[pid]["cpu"] = 0.0
                self.processes[pid]["io_rate"] = 0
                self.log_event(pid, self.processes[pid]["name"], "PROCESS_KILL", "-", 0.0, "BLOCKED")
                
                # If we killed the ransomware simulation process, stop simulation
                if pid == "15432":
                    self.active_simulation = "idle"
                    self.stop_event.set()
                return True
            return False

    def _run_normal_simulation(self):
        pid = "12903"
        name = "py_dev_compiler"
        
        while not self.stop_event.is_set():
            # Choose a random file that is NOT a honeytoken and is healthy
            files = [f for f in self.vfs.get_all_files() if not f["is_honeytoken"] and f["status"] in ("healthy", "restored")]
            if not files:
                time.sleep(1.0)
                continue
                
            target = random.choice(files)
            path = target["path"]
            
            # Simulate read then write
            self.log_event(pid, name, "FILE_READ", path, target["entropy"])
            time.sleep(random.uniform(0.2, 0.5))
            
            # Normal write appends normal words
            new_content = target["content"] + "\n# " + generate_normal_text(50)
            entropy = calculate_entropy(new_content)
            
            # Ask ML engine / prevention system if this write is allowed
            is_allowed = True
            if self.ml_engine:
                is_allowed = self.ml_engine.evaluate_activity(pid, name, "FILE_WRITE", path, entropy)
                
            if is_allowed:
                self.vfs.update_file(path, new_content)
                self.log_event(pid, name, "FILE_WRITE", path, entropy, "ALLOWED")
            else:
                self.log_event(pid, name, "FILE_WRITE", path, entropy, "BLOCKED")
                break
                
            time.sleep(random.uniform(1.0, 3.0))

    def _run_attack_simulation(self):
        pid = "15432"
        name = "wannacry_v3.exe"
        
        # Step 1: Directory traversal simulation (Discovery phase)
        self.log_event(pid, name, "DIR_TRAVERSAL", "corporate/", 0.0, "ALLOWED")
        time.sleep(0.6)
        self.log_event(pid, name, "DIR_TRAVERSAL", "documents/", 0.0, "ALLOWED")
        time.sleep(0.6)
        self.log_event(pid, name, "DIR_TRAVERSAL", "pictures/", 0.0, "ALLOWED")
        time.sleep(0.6)
        self.log_event(pid, name, "DIR_TRAVERSAL", "secure/", 0.0, "ALLOWED")
        time.sleep(0.6)

        # Get all files (prioritize regular files, but honeytoken will be hit in normal folder order)
        all_files = sorted(self.vfs.get_all_files(), key=lambda x: x["path"])
        
        for file_info in all_files:
            if self.stop_event.is_set():
                break
                
            path = file_info["path"]
            
            # Read phase
            self.log_event(pid, name, "FILE_READ", path, file_info["entropy"], "ALLOWED")
            time.sleep(0.15)
            
            # Encrypted content (very high entropy)
            enc_content = generate_encrypted_text(len(file_info["content"]) + 100)
            enc_entropy = calculate_entropy(enc_content)
            
            # Evaluate activity BEFORE write
            is_allowed = True
            if self.ml_engine:
                is_allowed = self.ml_engine.evaluate_activity(pid, name, "FILE_WRITE", path, enc_entropy, is_honeytoken=file_info["is_honeytoken"])
            
            if not is_allowed:
                self.log_event(pid, name, "FILE_WRITE", path, enc_entropy, "BLOCKED")
                # Kill this process as a result of blocking
                self.kill_process(pid)
                break
                
            # Perform simulated encryption write
            new_path = path.split('.')[0] + ".locked"
            self.vfs.update_file(path, enc_content, is_rename=True, new_path=new_path)
            
            # Mark file status as encrypted
            with self.vfs.lock:
                self.vfs.files[new_path]["status"] = "encrypted"
                
            self.log_event(pid, name, "FILE_WRITE", new_path, enc_entropy, "ALLOWED")
            
            # Rename log
            self.log_event(pid, name, "FILE_RENAME", f"{path} -> {new_path}", enc_entropy, "ALLOWED")
            
            time.sleep(0.2)
            
        # If simulation finished completely without being blocked (e.g. if prevention is off)
        if not self.stop_event.is_set() and self.active_simulation == "attack":
            # Write ransom note
            ransom_note_path = "corporate/RESTORE_FILES_README.txt"
            ransom_content = "All your files have been encrypted using AES-256! Pay 5 BTC to restore."
            self.vfs.files[ransom_note_path] = {
                "path": ransom_note_path,
                "content": ransom_content,
                "entropy": calculate_entropy(ransom_content),
                "is_honeytoken": False,
                "status": "encrypted",
                "last_modified": datetime.now().isoformat()
            }
            self.log_event(pid, name, "FILE_WRITE", ransom_note_path, calculate_entropy(ransom_content), "ALLOWED")
            self.active_simulation = "idle"
            with self.lock:
                if pid in self.processes:
                    self.processes[pid]["status"] = "idle"
                    self.processes[pid]["cpu"] = 0.0
                    self.processes[pid]["io_rate"] = 0
