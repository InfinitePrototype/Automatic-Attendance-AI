// Clock
function updateClock() {
    const clockElement = document.getElementById('clock');
    if (clockElement) {
        const now = new Date();
        clockElement.textContent = now.toLocaleString('en-US', { 
            weekday: 'short', month: 'short', day: 'numeric', 
            hour: '2-digit', minute: '2-digit', second: '2-digit'
        });
    }
}
setInterval(updateClock, 1000);
updateClock();

// Polling Dashboard Data
async function fetchDashboardStats() {
    try {
        const res = await fetch('/api/stats');
        const data = await res.json();
        
        document.getElementById('stat-total-students').textContent = data.total_students;
        document.getElementById('stat-present-today').textContent = data.present_today;
        document.getElementById('stat-absent-today').textContent = data.absent_today;
        document.getElementById('stat-unknown-visitors').textContent = data.unknown_visitors;
    } catch (e) {
        console.error('Failed to fetch stats', e);
    }
}

async function fetchLiveAttendance() {
    try {
        const res = await fetch('/api/attendance');
        const data = await res.json();
        const tbody = document.getElementById('attendance-tbody');
        if (!tbody) return;
        
        tbody.innerHTML = '';
        data.forEach(row => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${row.name}</td>
                <td>${row.date}</td>
                <td>${row.time}</td>
                <td><span class="badge badge-success">Present</span></td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error('Failed to fetch attendance', e);
    }
}

async function fetchUnknownVisitors() {
    try {
        const res = await fetch('/api/unknown');
        const data = await res.json();
        const grid = document.getElementById('unknown-grid');
        if (!grid) return;
        
        grid.innerHTML = '';
        data.forEach(item => {
            const timeStr = new Date(item.timestamp).toLocaleTimeString();
            const div = document.createElement('div');
            div.className = 'unknown-card';
            div.innerHTML = `
                <img src="/unknown_faces/${item.image_path}" alt="Unknown">
                <div class="time">${timeStr}</div>
            `;
            grid.appendChild(div);
        });
    } catch (e) {
        console.error('Failed to fetch unknown visitors', e);
    }
}

// Analytics Charts
async function initCharts() {
    if (!document.getElementById('weeklyChart')) return;
    
    // Weekly Attendance Chart
    try {
        const res = await fetch('/api/analytics/weekly');
        const data = await res.json();
        
        const ctx = document.getElementById('weeklyChart').getContext('2d');
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Present Students',
                    data: data.data,
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#f8fafc' } }
                },
                scales: {
                    y: { beginAtZero: true, grid: { color: 'rgba(255,255,255,0.1)' }, ticks: { color: '#94a3b8' } },
                    x: { grid: { display: false }, ticks: { color: '#94a3b8' } }
                }
            }
        });
    } catch (e) { console.error(e); }

    // Student Chart
    try {
        const res = await fetch('/api/analytics/student');
        const data = await res.json();
        
        const ctx2 = document.getElementById('studentChart').getContext('2d');
        new Chart(ctx2, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Attendance Count',
                    data: data.data,
                    backgroundColor: '#10b981',
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#f8fafc' } }
                },
                scales: {
                    y: { beginAtZero: true, grid: { color: 'rgba(255,255,255,0.1)' }, ticks: { color: '#94a3b8' } },
                    x: { grid: { display: false }, ticks: { color: '#94a3b8' } }
                }
            }
        });
    } catch (e) { console.error(e); }
}

// Registration
function initRegistration() {
    const form = document.getElementById('register-form');
    if (!form) return;
    
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const nameInput = document.getElementById('student-name').value;
        const btn = form.querySelector('button');
        const status = document.getElementById('register-status');
        const videoContainer = document.getElementById('register-video-container');
        const videoImg = document.getElementById('register-video');
        
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Capturing... Look at the camera';
        
        try {
            const formData = new FormData();
            formData.append('name', nameInput);
            
            const res = await fetch('/api/register', {
                method: 'POST',
                body: formData
            });
            const data = await res.json();
            
            if (data.error) {
                status.innerHTML = `<div style="color: #ef4444; margin-top: 10px;">${data.error}</div>`;
                btn.disabled = false;
                btn.innerHTML = '<i class="fa-solid fa-camera"></i> Start Registration Capture';
                return;
            }
            
            status.innerHTML = `<div style="color: #3b82f6; margin-top: 10px;">${data.message}. Please look at the camera.</div>`;
            
            // Show video feed
            if (videoContainer && videoImg) {
                videoContainer.style.display = 'block';
                videoImg.src = "/video_feed?" + new Date().getTime();
            }
            
            // Poll for completion
            const pollInterval = setInterval(async () => {
                try {
                    const statusRes = await fetch('/api/register/status');
                    const statusData = await statusRes.json();
                    
                    if (!statusData.is_registering) {
                        clearInterval(pollInterval);
                        
                        if (videoContainer && videoImg) {
                            videoContainer.style.display = 'none';
                            videoImg.src = "";
                        }
                        
                        status.innerHTML = `<div style="color: #10b981; margin-top: 10px;">Successfully registered ${nameInput}!</div>`;
                        btn.disabled = false;
                        btn.innerHTML = '<i class="fa-solid fa-camera"></i> Start Registration Capture';
                        form.reset();
                    }
                } catch (err) {
                    console.error("Polling error", err);
                }
            }, 1000);
            
        } catch (e) {
            status.innerHTML = `<div style="color: #ef4444; margin-top: 10px;">Error occurred.</div>`;
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-camera"></i> Start Registration Capture';
        }
    });
}

// Reports
function initReports() {
    const btns = document.querySelectorAll('.generate-report-btn');
    if (!btns.length) return;
    
    btns.forEach(btn => {
        btn.addEventListener('click', async (e) => {
            const format = e.target.dataset.format;
            const originalText = e.target.innerHTML;
            e.target.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Generating...';
            e.target.disabled = true;
            
            try {
                const res = await fetch(`/api/reports/generate?format=${format}`);
                const data = await res.json();
                alert(`Report generated: ${data.filename}`);
            } catch (err) {
                alert('Error generating report');
            }
            
            e.target.innerHTML = originalText;
            e.target.disabled = false;
        });
    });
}

// Initializers
if (window.location.pathname === '/') {
    fetchDashboardStats();
    fetchLiveAttendance();
    fetchUnknownVisitors();
    setInterval(fetchDashboardStats, 3000);
    setInterval(fetchLiveAttendance, 3000);
    setInterval(fetchUnknownVisitors, 3000);
}

document.addEventListener('DOMContentLoaded', () => {
    initCharts();
    initRegistration();
    initReports();
});
