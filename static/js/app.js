// State variables
let currentFiles = [];
let currentLogs = [];
let currentProcesses = [];
let metricsHistory = [];
let config = {};
let activeSimulationState = "idle";
let selectedFile = null;

// DOM Elements
const btnStartNormal = document.getElementById('btn-start-normal');
const btnStartAttack = document.getElementById('btn-start-attack');
const btnStopSim = document.getElementById('btn-stop-sim');
const btnReset = document.getElementById('btn-reset');
const btnDismissAlert = document.getElementById('btn-dismiss-alert');
const btnManualRestore = document.getElementById('btn-manual-restore');

const alertBanner = document.getElementById('system-alert-banner');
const alertTitle = document.getElementById('alert-title');
const alertDesc = document.getElementById('alert-desc');

const valThreatScore = document.getElementById('val-threat-score');
const subThreatScore = document.getElementById('sub-threat-score');
const cardThreatScore = document.getElementById('card-threat-score');

const valShieldStatus = document.getElementById('val-shield-status');
const cardShieldStatus = document.getElementById('card-shield-status');
const toggleAutoBlock = document.getElementById('toggle-auto-block');
const labelAutoBlock = document.getElementById('label-auto-block');

const valHealthyFiles = document.getElementById('val-healthy-files');
const cardHealthyFiles = document.getElementById('card-healthy-files');
const subHealthyFiles = document.getElementById('sub-healthy-files');

const valBackupCount = document.getElementById('val-backup-count');

const filesMatrixContainer = document.getElementById('files-matrix-container');
const processTableBody = document.getElementById('process-table-body');
const socTerminalContainer = document.getElementById('soc-terminal-container');
const timelineSvg = document.getElementById('timeline-svg');

// Sliders and Config
const sliderEntropy = document.getElementById('slider-entropy-threshold');
const valEntropy = document.getElementById('val-entropy-threshold');
const sliderWriteRate = document.getElementById('slider-write-rate-threshold');
const valWriteRate = document.getElementById('val-write-rate-threshold');
const sliderMl = document.getElementById('slider-ml-threshold');
const valMl = document.getElementById('val-ml-threshold');

const policyButtons = [
    document.getElementById('policy-restore'),
    document.getElementById('policy-block'),
    document.getElementById('policy-log')
];

// Modal Elements
const modalOverlay = document.getElementById('file-inspect-overlay');
const modalTitle = document.getElementById('modal-file-title');
const modalStatus = document.getElementById('modal-file-status');
const modalEntropy = document.getElementById('modal-file-entropy');
const modalContent = document.getElementById('modal-file-content');
const btnCloseModal = document.getElementById('btn-close-modal');

// API helpers
async function fetchAPI(url, method = 'GET', body = null) {
    try {
        const options = { method };
        if (body) {
            options.headers = { 'Content-Type': 'application/json' };
            options.body = JSON.stringify(body);
        }
        const res = await fetch(url, options);
        return await res.json();
    } catch (err) {
        console.error(`Error requesting ${url}:`, err);
    }
}

// Format date for logs
function getFileIcon(filename, status) {
    if (status === 'encrypted' || filename.endsWith('.locked') || filename.endsWith('.crypt')) {
        return '🔒';
    }
    const ext = filename.split('.').pop().toLowerCase();
    if (['xlsx', 'xls', 'csv'].includes(ext)) return '📊';
    if (['db', 'sql', 'sqlite'].includes(ext)) return '🗄️';
    if (['docx', 'doc', 'pdf'].includes(ext)) return '📄';
    if (['jpg', 'png', 'gif', 'jpeg'].includes(ext)) return '🖼️';
    if (['conf', 'ini', 'cfg', 'json'].includes(ext)) return '⚙️';
    return '📝';
}

// Initial Configuration setup
function setupConfigListeners() {
    toggleAutoBlock.addEventListener('change', () => {
        const active = toggleAutoBlock.checked;
        labelAutoBlock.textContent = active ? "Auto-Blocking ON" : "Auto-Blocking OFF";
        fetchAPI('/api/configure', 'POST', { auto_block: active });
    });

    sliderEntropy.addEventListener('input', () => {
        valEntropy.textContent = `${sliderEntropy.value} H`;
        fetchAPI('/api/configure', 'POST', { entropy_threshold: parseFloat(sliderEntropy.value) });
    });

    sliderWriteRate.addEventListener('input', () => {
        valWriteRate.textContent = `${sliderWriteRate.value} writes/s`;
        fetchAPI('/api/configure', 'POST', { write_rate_threshold: parseFloat(sliderWriteRate.value) });
    });

    sliderMl.addEventListener('input', () => {
        valMl.textContent = `${sliderMl.value}%`;
        fetchAPI('/api/configure', 'POST', { ml_model_threshold: parseFloat(sliderMl.value) });
    });

    policyButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            policyButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            fetchAPI('/api/configure', 'POST', { policy: btn.dataset.policy });
        });
    });
}

// Update settings UI from backend
function updateConfigUI(cfg) {
    config = cfg;
    toggleAutoBlock.checked = cfg.auto_block;
    labelAutoBlock.textContent = cfg.auto_block ? "Auto-Blocking ON" : "Auto-Blocking OFF";
    
    sliderEntropy.value = cfg.entropy_threshold;
    valEntropy.textContent = `${cfg.entropy_threshold} H`;

    sliderWriteRate.value = cfg.write_rate_threshold;
    valWriteRate.textContent = `${cfg.write_rate_threshold} writes/s`;

    sliderMl.value = cfg.ml_model_threshold;
    valMl.textContent = `${cfg.ml_model_threshold}%`;

    policyButtons.forEach(btn => {
        if (btn.dataset.policy === cfg.policy) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
}

// Simulation Controls
btnStartNormal.addEventListener('click', async () => {
    await fetchAPI('/api/simulate/start', 'POST', { type: 'normal' });
    updateSystemState();
});

btnStartAttack.addEventListener('click', async () => {
    await fetchAPI('/api/simulate/start', 'POST', { type: 'attack' });
    updateSystemState();
});

btnStopSim.addEventListener('click', async () => {
    await fetchAPI('/api/simulate/stop', 'POST');
    updateSystemState();
});

btnReset.addEventListener('click', async () => {
    await fetchAPI('/api/action/reset', 'POST');
    alertBanner.style.display = 'none';
    updateSystemState();
});

btnDismissAlert.addEventListener('click', () => {
    alertBanner.style.display = 'none';
});

btnManualRestore.addEventListener('click', async () => {
    const res = await fetchAPI('/api/action/restore', 'POST');
    if (res && res.status === 'success') {
        updateSystemState();
    }
});

// Modal close
btnCloseModal.addEventListener('click', () => {
    modalOverlay.classList.remove('active');
    selectedFile = null;
});

modalOverlay.addEventListener('click', (e) => {
    if (e.target === modalOverlay) {
        modalOverlay.classList.remove('active');
        selectedFile = null;
    }
});

// Open inspect file modal
function inspectFile(file) {
    selectedFile = file;
    modalTitle.textContent = `File Details: ${file.path}`;
    modalStatus.textContent = file.status.toUpperCase();
    
    // Set status coloring
    modalStatus.className = 'meta-value';
    if (file.status === 'healthy') modalStatus.style.color = 'var(--glow-green)';
    else if (file.status === 'encrypted') modalStatus.style.color = 'var(--glow-red)';
    else if (file.status === 'restored') modalStatus.style.color = 'var(--glow-blue)';
    else if (file.status === 'honeytoken') modalStatus.style.color = 'var(--glow-amber)';

    modalEntropy.textContent = `${file.entropy} H`;
    modalContent.textContent = file.content;
    modalOverlay.classList.add('active');
}

// Render dynamic UI components
function renderFiles(files) {
    currentFiles = files;
    filesMatrixContainer.innerHTML = '';
    
    // Sort files alphabetically
    files.sort((a, b) => a.path.localeCompare(b.path));

    files.forEach(file => {
        const tile = document.createElement('div');
        tile.className = `file-tile ${file.status}`;
        
        const pathParts = file.path.split('/');
        const folder = pathParts.length > 1 ? pathParts[0] + '/' : '';
        const name = pathParts[pathParts.length - 1];
        
        tile.innerHTML = `
            <span class="file-icon">${getFileIcon(file.path, file.status)}</span>
            <div class="file-name" title="${name}">${name}</div>
            <div class="file-folder">${folder}</div>
        `;
        
        tile.addEventListener('click', () => inspectFile(file));
        filesMatrixContainer.appendChild(tile);
        
        // If this file is currently inspected, update modal content live
        if (selectedFile && selectedFile.path === file.path) {
            modalEntropy.textContent = `${file.entropy} H`;
            modalContent.textContent = file.content;
            modalStatus.textContent = file.status.toUpperCase();
        }
    });

    // Update healthy files metrics
    const totalFiles = files.filter(f => !f.is_honeytoken).length;
    const healthyFiles = files.filter(f => f.status === 'healthy' || f.status === 'restored').length;
    valHealthyFiles.textContent = `${healthyFiles} / ${totalFiles}`;
    
    const compromised = files.filter(f => f.status === 'encrypted').length;
    
    // Visual indicators for file health card
    if (compromised > 0) {
        cardHealthyFiles.className = 'glass-panel metric-card danger';
        subHealthyFiles.innerHTML = `<span style="color: var(--glow-red);">⚠️ ${compromised} files encrypted</span>`;
    } else if (files.some(f => f.status === 'restored')) {
        cardHealthyFiles.className = 'glass-panel metric-card secure';
        subHealthyFiles.innerHTML = `<span style="color: var(--glow-blue);">💎 Protected & restored</span>`;
    } else {
        cardHealthyFiles.className = 'glass-panel metric-card secure';
        subHealthyFiles.innerHTML = `<span>🟢 No threats detected</span>`;
    }
}

function renderProcesses(processes) {
    currentProcesses = processes;
    processTableBody.innerHTML = '';
    
    processes.forEach(proc => {
        const row = document.createElement('tr');
        row.className = 'process-row';
        
        const cpuWidth = Math.min(proc.cpu * 3, 100);
        const badgeClass = `badge-${proc.status}`;
        
        let actionBtn = '';
        if (proc.status === 'running') {
            actionBtn = `<button class="btn" style="padding: 4px 8px; font-size: 0.75rem; border-radius: 4px;" onclick="killProcess('${proc.pid}')">Kill</button>`;
        } else {
            actionBtn = `<span style="color: var(--text-muted); font-size: 0.75rem;">-</span>`;
        }

        row.innerHTML = `
            <td style="font-family: 'Fira Code', monospace; font-weight: 500;">${proc.pid}</td>
            <td style="font-weight: 600;">${proc.name}</td>
            <td><span class="badge ${proc.type === 'malicious' ? 'badge-terminated' : 'badge-idle'}" style="font-size: 0.65rem;">${proc.type}</span></td>
            <td>
                <div class="cpu-bar-bg">
                    <div class="cpu-bar-fill" style="width: ${cpuWidth}px; background-color: ${proc.type === 'malicious' ? 'var(--glow-red)' : 'var(--glow-blue)'}"></div>
                </div>
                <span>${proc.cpu}%</span>
            </td>
            <td>${proc.io_rate} writes/s</td>
            <td><span class="badge ${badgeClass}">${proc.status}</span></td>
            <td>${actionBtn}</td>
        `;
        
        processTableBody.appendChild(row);
    });
}

// Expose kill function globally for inline onclick
window.killProcess = async function(pid) {
    await fetchAPI('/api/action/kill', 'POST', { pid });
    updateSystemState();
};

function renderLogs(logs) {
    // Show only new logs, or redraw all if length changes
    const shouldScroll = socTerminalContainer.scrollHeight - socTerminalContainer.scrollTop <= socTerminalContainer.clientHeight + 40;
    
    socTerminalContainer.innerHTML = '';
    logs.forEach(log => {
        const line = document.createElement('div');
        
        let typeClass = 'info';
        if (log.status === 'BLOCKED') typeClass = 'danger';
        else if (log.operation.includes('RESTORE')) typeClass = 'success';
        else if (log.operation.includes('TRAVERSAL') || log.entropy > config.entropy_threshold) typeClass = 'warning';
        
        line.className = `terminal-line ${typeClass}`;
        
        // Formatted log printout
        let logText = `[${log.timestamp}] [PID:${log.pid} ${log.name}] ${log.operation} -> ${log.path}`;
        if (log.operation === 'FILE_WRITE') {
            logText += ` (entropy: ${log.entropy})`;
        }
        logText += ` [${log.status}]`;
        
        line.textContent = logText;
        socTerminalContainer.appendChild(line);
    });

    if (shouldScroll) {
        socTerminalContainer.scrollTop = socTerminalContainer.scrollHeight;
    }
}

// Render dynamic SVG graph
function renderTimelineGraph(history) {
    metricsHistory = history;
    
    const svgWidth = timelineSvg.clientWidth;
    const svgHeight = timelineSvg.clientHeight;
    
    timelineSvg.innerHTML = '';
    
    if (history.length < 2) {
        // Draw standard empty placeholder text
        const txt = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        txt.setAttribute('x', svgWidth / 2);
        txt.setAttribute('y', svgHeight / 2);
        txt.setAttribute('text-anchor', 'middle');
        txt.setAttribute('fill', 'var(--text-muted)');
        txt.setAttribute('font-size', '0.85rem');
        txt.textContent = "Waiting for simulation metrics...";
        timelineSvg.appendChild(txt);
        return;
    }

    const padding = 15;
    const chartW = svgWidth - padding * 2;
    const chartH = svgHeight - padding * 2;
    
    // Draw background horizontal grid lines
    for (let i = 0; i <= 4; i++) {
        const y = padding + (chartH * i / 4);
        const val = 100 - (25 * i);
        
        const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        line.setAttribute('x1', padding);
        line.setAttribute('y1', y);
        line.setAttribute('x2', svgWidth - padding);
        line.setAttribute('y2', y);
        line.setAttribute('stroke', 'rgba(255,255,255,0.04)');
        line.setAttribute('stroke-width', '1');
        timelineSvg.appendChild(line);

        const txt = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        txt.setAttribute('x', padding);
        txt.setAttribute('y', y - 4);
        txt.setAttribute('fill', 'rgba(255,255,255,0.2)');
        txt.setAttribute('font-size', '0.6rem');
        txt.textContent = `${val}%`;
        timelineSvg.appendChild(txt);
    }

    // Map history points to coordinates
    let pointsPath = "";
    let fillPath = `M ${padding} ${padding + chartH} `;
    
    const maxIdx = history.length - 1;
    
    history.forEach((pt, idx) => {
        const x = padding + (idx / maxIdx) * chartW;
        const y = padding + chartH - (pt.score / 100.0) * chartH;
        
        pointsPath += `${idx === 0 ? 'M' : 'L'} ${x} ${y} `;
        fillPath += `L ${x} ${y} `;
    });
    
    fillPath += `L ${padding + chartW} ${padding + chartH} Z`;

    // Render Gradient Fill under graph
    const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
    defs.innerHTML = `
        <linearGradient id="chartGrad" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="rgba(239, 68, 68, 0.25)" />
            <stop offset="100%" stop-color="rgba(239, 68, 68, 0.0)" />
        </linearGradient>
    `;
    timelineSvg.appendChild(defs);

    const fillArea = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    fillArea.setAttribute('d', fillPath);
    fillArea.setAttribute('fill', 'url(#chartGrad)');
    timelineSvg.appendChild(fillArea);

    // Draw main score path
    const mainPath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    mainPath.setAttribute('d', pointsPath);
    mainPath.setAttribute('fill', 'none');
    
    // Choose path color based on latest status
    const latestStatus = history[history.length - 1].status;
    let strokeColor = 'var(--glow-green)';
    if (latestStatus === 'WARNING') strokeColor = 'var(--glow-amber)';
    else if (latestStatus === 'THREAT_BLOCKED') strokeColor = 'var(--glow-red)';
    
    mainPath.setAttribute('stroke', strokeColor);
    mainPath.setAttribute('stroke-width', '2.5');
    mainPath.setAttribute('stroke-linecap', 'round');
    mainPath.setAttribute('stroke-linejoin', 'round');
    timelineSvg.appendChild(mainPath);
    
    // Draw dots at critical warning points or final points
    const finalPt = history[history.length - 1];
    const finalX = padding + chartW;
    const finalY = padding + chartH - (finalPt.score / 100.0) * chartH;
    
    const dot = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    dot.setAttribute('cx', finalX);
    dot.setAttribute('cy', finalY);
    dot.setAttribute('r', '4');
    dot.setAttribute('fill', strokeColor);
    timelineSvg.appendChild(dot);
}

// Fetch all status states from backend API
async function updateSystemState() {
    const status = await fetchAPI('/api/status');
    if (!status) return;

    activeSimulationState = status.simulation_state;

    // Show/hide simulation stop controls
    if (activeSimulationState !== 'idle') {
        btnStartNormal.style.display = 'none';
        btnStartAttack.style.display = 'none';
        btnStopSim.style.display = 'flex';
        btnStopSim.innerHTML = `<span>⏹️</span> Stop Sim (${activeSimulationState.toUpperCase()})`;
    } else {
        btnStartNormal.style.display = 'flex';
        btnStartAttack.style.display = 'flex';
        btnStopSim.style.display = 'none';
    }

    // Update configs once on startup, then keep in sync
    if (Object.keys(config).length === 0) {
        updateConfigUI(status.config);
    }

    // Update Threat Metrics Score Display
    const scoreVal = parseFloat(status.threat_score);
    valThreatScore.textContent = `${scoreVal.toFixed(1)}%`;
    
    if (status.threat_status === 'SECURE') {
        cardThreatScore.className = 'glass-panel metric-card secure';
        subThreatScore.innerHTML = `<span>🟢 System status: SECURE</span>`;
    } else if (status.threat_status === 'WARNING') {
        cardThreatScore.className = 'glass-panel metric-card warning';
        subThreatScore.innerHTML = `<span style="color: var(--glow-amber);">⚠️ Anomaly Warning active</span>`;
    } else if (status.threat_status === 'THREAT_BLOCKED') {
        cardThreatScore.className = 'glass-panel metric-card danger';
        subThreatScore.innerHTML = `<span style="color: var(--glow-red);">💀 Ransomware attack BLOCKED</span>`;
    }

    // Prevention Shield
    if (status.config.auto_block) {
        valShieldStatus.textContent = "ACTIVE";
        cardShieldStatus.className = 'glass-panel metric-card secure';
    } else {
        valShieldStatus.textContent = "DISABLED";
        cardShieldStatus.className = 'glass-panel metric-card warning';
    }

    // Show Alert overlay if threat blocked
    if (status.threat_status === 'THREAT_BLOCKED' && status.blocked_process) {
        alertBanner.style.display = 'flex';
        alertTitle.textContent = "MALICIOUS RANSOMWARE ACTIVITY BLOCKED";
        
        let policyDesc = "";
        if (status.config.policy === 'block_and_restore') {
            policyDesc = "The process was killed immediately. All modifications were blocked, and encrypted files were recovered from Shadow Backups.";
        } else if (status.config.policy === 'block_only') {
            policyDesc = "The process was terminated. Write operations were blocked to prevent further infection.";
        } else {
            policyDesc = "Alert log recorded. (Log Only policy selected - encryption was permitted).";
        }
        
        alertDesc.textContent = `Process ID ${status.blocked_process.pid} (${status.blocked_process.name}) triggered threat score alert. Reason: ${status.blocked_reason}. ${policyDesc}`;
    }

    // Fetch other lists parallel
    const [files, processes, logs, history] = await Promise.all([
        fetchAPI('/api/files'),
        fetchAPI('/api/processes'),
        fetchAPI('/api/logs'),
        fetchAPI('/api/metrics_history')
    ]);

    if (files) renderFiles(files);
    if (processes) renderProcesses(processes);
    if (logs) renderLogs(logs);
    if (history) renderTimelineGraph(history);
    
    // Update backups count
    if (files) {
        const backupCount = files.length;
        valBackupCount.textContent = backupCount;
    }
}
// URL Threat Intelligence Scanner Logic
const btnScanUrl = document.getElementById('btn-scan-url');
const inputScanUrl = document.getElementById('input-scan-url');
const scanProgressContainer = document.getElementById('scan-progress-container');
const scanProgressLabel = document.getElementById('scan-progress-label');
const scanProgressPercent = document.getElementById('scan-progress-percent');
const scanProgressFill = document.getElementById('scan-progress-fill');
const scanResultsContainer = document.getElementById('scan-results-container');

const resDomain = document.getElementById('scan-res-domain');
const resClass = document.getElementById('scan-res-class');
const resScore = document.getElementById('scan-res-score');
const resMitre = document.getElementById('scan-res-mitre');
const resRecommend = document.getElementById('scan-res-recommend');

if (btnScanUrl) {
    btnScanUrl.addEventListener('click', async () => {
        const url = inputScanUrl.value.trim();
        if (!url) {
            alert("Please enter a valid URL to scan.");
            return;
        }

        // Reset display
        scanResultsContainer.style.display = 'none';
        scanProgressContainer.style.display = 'block';
        scanProgressFill.style.width = '0%';
        scanProgressPercent.textContent = '0%';
        scanProgressLabel.textContent = 'Resolving domain IP and DNS records...';

        let percent = 0;
        btnScanUrl.disabled = true;

        const interval = setInterval(() => {
            percent += 5;
            if (percent > 100) percent = 100;
            
            scanProgressFill.style.width = `${percent}%`;
            scanProgressPercent.textContent = `${percent}%`;

            if (percent === 30) {
                scanProgressLabel.textContent = 'Querying global cyber threat intelligence database...';
            } else if (percent === 65) {
                scanProgressLabel.textContent = 'Running deep behavioral and query entropy analysis...';
            } else if (percent === 90) {
                scanProgressLabel.textContent = 'Compiling threat risk report...';
            }

            if (percent >= 100) {
                clearInterval(interval);
                executeUrlScan(url);
            }
        }, 60);
    });
}

async function executeUrlScan(url) {
    try {
        const result = await fetchAPI('/api/scan/url', 'POST', { url });
        btnScanUrl.disabled = false;
        scanProgressContainer.style.display = 'none';

        if (result && result.status === 'success') {
            resDomain.textContent = result.domain;
            resClass.textContent = result.classification.toUpperCase();
            resScore.textContent = `${result.threat_score.toFixed(1)}%`;
            resMitre.textContent = result.mitre_mapping;
            resRecommend.textContent = result.recommendation;

            // Set color coding for risk score
            if (result.threat_score >= 70) {
                resScore.style.color = 'var(--glow-red)';
                resClass.style.color = 'var(--glow-red)';
            } else if (result.threat_score >= 30) {
                resScore.style.color = 'var(--glow-amber)';
                resClass.style.color = 'var(--glow-amber)';
            } else {
                resScore.style.color = 'var(--glow-green)';
                resClass.style.color = 'var(--glow-green)';
            }

            scanResultsContainer.style.display = 'block';
        } else {
            alert(result ? result.message : "Error scanning target URL");
        }
    } catch (err) {
        console.error(err);
        btnScanUrl.disabled = false;
        scanProgressContainer.style.display = 'none';
        alert("Authentication failed or server error during scan.");
    }
}

// Set loop interval for updates
setupConfigListeners();
updateSystemState();
setInterval(updateSystemState, 850);
