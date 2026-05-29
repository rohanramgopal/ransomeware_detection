import time
from collections import defaultdict

class RansomwareDetector:
    def __init__(self, simulator):
        self.simulator = simulator
        # Link simulator back to ml engine
        self.simulator.ml_engine = self
        
        # Configuration parameters (can be adjusted via API)
        self.config = {
            "entropy_threshold": 6.0,          # Anything above 6.0 is flagged high entropy
            "write_rate_threshold": 3.0,       # Max file writes allowed per second per process
            "ml_model_threshold": 65.0,        # Threat score threshold out of 100
            "auto_block": True,                # Automatic response active
            "policy": "block_and_restore"      # block_and_restore, block_only, log_only
        }
        
        # State tracking for behavioral analysis
        # Map of process_id -> list of timestamps of recent writes
        self.process_write_times = defaultdict(list)
        # Map of process_id -> list of recent write entropies
        self.process_write_entropies = defaultdict(list)
        # Map of process_id -> list of recent file paths
        self.process_write_paths = defaultdict(list)
        
        # Latest threat score and alert status
        self.threat_score = 0.0
        self.threat_status = "SECURE"  # SECURE, WARNING, THREAT_BLOCKED
        self.blocked_process = None
        self.blocked_reason = ""
        
        # Historical metrics for dashboard charts (up to 30 items)
        self.metrics_history = []

    def reset_threat_state(self):
        self.threat_score = 0.0
        self.threat_status = "SECURE"
        self.blocked_process = None
        self.blocked_reason = ""
        self.process_write_times.clear()
        self.process_write_entropies.clear()
        self.process_write_paths.clear()

    def update_config(self, new_config):
        for key, val in new_config.items():
            if key in self.config:
                # Convert types
                if key in ["entropy_threshold", "write_rate_threshold", "ml_model_threshold"]:
                    self.config[key] = float(val)
                elif key == "auto_block":
                    self.config[key] = bool(val)
                else:
                    self.config[key] = str(val)

    def evaluate_activity(self, pid, process_name, operation, path, entropy, is_honeytoken=False):
        """
        Evaluates a file system activity event in real time.
        Returns: True if the activity is ALLOWED, False if BLOCKED.
        """
        now = time.time()
        
        # Clean old records (older than 5 seconds) to maintain a moving window
        self._prune_history(pid, now)
        
        # 1. Check Honeytoken Violation (Immediate threat)
        if is_honeytoken:
            self.threat_score = 100.0
            self.threat_status = "THREAT_BLOCKED" if self.config["auto_block"] else "WARNING"
            self.blocked_process = {"pid": pid, "name": process_name}
            self.blocked_reason = f"Honeytoken access: Modified decoy file '{path}'"
            
            # Save history point
            self._record_history_point()
            
            if self.config["auto_block"]:
                self._apply_remediation(pid)
                return False if self.config["policy"] in ["block_and_restore", "block_only"] else True
            return True

        # Track writes
        if operation == "FILE_WRITE":
            self.process_write_times[pid].append(now)
            self.process_write_entropies[pid].append(entropy)
            self.process_write_paths[pid].append(path)

        # 2. Extract features for ML / Behavioral assessment
        recent_writes = self.process_write_times[pid]
        recent_entropies = self.process_write_entropies[pid]
        
        # Feature 1: Write Rate (writes per second in a 3-second window)
        write_rate = len(recent_writes) / 3.0 if recent_writes else 0.0
        
        # Feature 2: Average Entropy of recent writes
        avg_entropy = sum(recent_entropies) / len(recent_entropies) if recent_entropies else 0.0
        
        # Feature 3: Crypt extension rename check
        rename_suspicion = 0.0
        if path.endswith((".locked", ".crypt")):
            rename_suspicion = 10.0
        
        # 3. Behavioral Machine Learning Model (Decision Matrix)
        # Compute normalized scores (0 to 10)
        rate_score = min((write_rate / self.config["write_rate_threshold"]) * 10.0, 10.0)
        entropy_score = 0.0
        if avg_entropy > 4.5:
            # Scale entropy between 4.5 and 8.0 to a 0-10 score
            entropy_score = min(((avg_entropy - 4.5) / (8.0 - 4.5)) * 10.0, 10.0)
            
        # Overall Machine Learning / Heuristic Threat Score (out of 100)
        # Weights: 30% Write Rate, 40% File Entropy, 30% Extension Renaming Heuristics
        ml_score = (0.3 * rate_score + 0.4 * entropy_score + 0.3 * rename_suspicion) * 10.0
        ml_score = round(ml_score, 2)
        
        # Update system-wide threat score to the maximum observed process score
        if ml_score > self.threat_score:
            self.threat_score = ml_score

        # Determine if threshold is breached
        if self.threat_score >= self.config["ml_model_threshold"]:
            if self.threat_status != "THREAT_BLOCKED":
                self.threat_status = "WARNING"
                self.blocked_process = {"pid": pid, "name": process_name}
                self.blocked_reason = f"ML score ({ml_score}%) exceeded threshold. High write rate ({write_rate:.1f}/s) and high entropy ({avg_entropy:.2f})."
                
                # Check for Auto-Blocking Response
                if self.config["auto_block"]:
                    self.threat_status = "THREAT_BLOCKED"
                    self._record_history_point()
                    self._apply_remediation(pid)
                    return False if self.config["policy"] in ["block_and_restore", "block_only"] else True
        else:
            if self.threat_status == "WARNING":
                # Recover to secure if threat score drops
                self.threat_status = "SECURE"
                self.blocked_process = None
                self.blocked_reason = ""

        self._record_history_point()
        return True

    def _prune_history(self, pid, now):
        # Keep only events from the last 3 seconds
        window = 3.0
        indices_to_keep = [i for i, t in enumerate(self.process_write_times[pid]) if now - t <= window]
        
        self.process_write_times[pid] = [self.process_write_times[pid][i] for i in indices_to_keep]
        self.process_write_entropies[pid] = [self.process_write_entropies[pid][i] for i in indices_to_keep]
        self.process_write_paths[pid] = [self.process_write_paths[pid][i] for i in indices_to_keep]

    def _record_history_point(self):
        # Save timestamp, threat score, and status to memory list for UI charts
        point = {
            "timestamp": time.strftime("%H:%M:%S"),
            "score": self.threat_score,
            "status": self.threat_status
        }
        self.metrics_history.append(point)
        if len(self.metrics_history) > 30:
            self.metrics_history.pop(0)

    def _apply_remediation(self, pid):
        # Trigger process termination in the simulator
        self.simulator.kill_process(pid)
        
        # If policy is block_and_restore, perform simulated volume shadow copy recovery
        if self.config["policy"] == "block_and_restore":
            restored = self.simulator.vfs.restore_from_backup()
            self.simulator.log_event(
                "SYSTEM", 
                "kernel_prevention_filter", 
                "SHADOW_COPY_RESTORE", 
                f"Restored {restored} files from snapshot", 
                0.0, 
                "ALLOWED"
            )
