// ===== Employee Dashboard Functions =====
async function loadEmployeeDashboard() {
    try {
        // Load statistics
        await Promise.all([
            loadEmployeeStats(),
            loadRecentLeaves(),
            loadRecentTrainings()
        ]);
    } catch (error) {
        console.error('Error loading dashboard:', error);
        showAlert('Failed to load dashboard data', 'danger');
    }
}

async function loadEmployeeStats() {
    try {
        const [leaveStats, trainingStats, attendanceStats] = await Promise.all([
            getData('/leave/api/stats'),
            getData('/training/api/stats'),
            getData('/attendance/api/stats')
        ]);
        
        document.getElementById('leaveCount').textContent = leaveStats.total;
        document.getElementById('approvedCount').textContent = leaveStats.approved;
        document.getElementById('enrolledCount').textContent = trainingStats.enrollments;
        document.getElementById('attendanceCount').textContent = attendanceStats.pending;
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

async function loadRecentLeaves() {
    try {
        const leaves = await getData('/leave/api/requests');
        const recentLeaves = leaves.slice(0, 5);
        
        const container = document.getElementById('recentLeaves');
        if (recentLeaves.length === 0) {
            container.innerHTML = '<p class="text-muted">No recent leave requests</p>';
            return;
        }
        
        let html = '<div class="list-group list-group-flush">';
        recentLeaves.forEach(leave => {
            const badgeClass = getStatusBadgeClass(leave.status);
            html += `
                <div class="list-group-item">
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <strong>${leave.leave_type}</strong>
                            <br>
                            <small class="text-muted">
                                ${formatDate(leave.start_date)} - ${formatDate(leave.end_date)}
                                (${leave.days_count} days)
                            </small>
                        </div>
                        <span class="badge bg-${badgeClass}">${leave.status}</span>
                    </div>
                </div>
            `;
        });
        html += '</div>';
        container.innerHTML = html;
    } catch (error) {
        console.error('Error loading recent leaves:', error);
    }
}

async function loadRecentTrainings() {
    try {
        const enrollments = await getData('/training/api/enrollments');
        const recent = enrollments.slice(0, 5);
        
        const container = document.getElementById('recentTrainings');
        if (recent.length === 0) {
            container.innerHTML = '<p class="text-muted">No enrolled training programs</p>';
            return;
        }
        
        let html = '<div class="list-group list-group-flush">';
        recent.forEach(enrollment => {
            const badgeClass = getStatusBadgeClass(enrollment.status);
            html += `
                <div class="list-group-item">
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <strong>${enrollment.training_title}</strong>
                            <br>
                            <small class="text-muted">
                                Enrolled: ${formatDate(enrollment.enrollment_date)}
                            </small>
                        </div>
                        <span class="badge bg-${badgeClass}">${enrollment.status}</span>
                    </div>
                </div>
            `;
        });
        html += '</div>';
        container.innerHTML = html;
    } catch (error) {
        console.error('Error loading recent trainings:', error);
    }
}

// ===== Admin Dashboard Functions =====
async function loadAdminDashboard() {
    try {
        await Promise.all([
            loadAdminStats(),
            loadAdminCharts(),
            loadPendingApprovals()
        ]);
    } catch (error) {
        console.error('Error loading admin dashboard:', error);
        showAlert('Failed to load dashboard data', 'danger');
    }
}

async function loadAdminStats() {
    try {
        const [leaveStats, trainingStats, attendanceStats] = await Promise.all([
            getData('/leave/api/stats'),
            getData('/training/api/stats'),
            getData('/attendance/api/stats')
        ]);
        
        document.getElementById('pendingLeaves').textContent = leaveStats.pending;
        document.getElementById('activeTrainings').textContent = trainingStats.ongoing;
        document.getElementById('pendingAttendance').textContent = attendanceStats.pending;
        document.getElementById('totalEmployees').textContent = '20'; // Could be from API
    } catch (error) {
        console.error('Error loading admin stats:', error);
    }
}

async function loadAdminCharts() {
    try {
        const [leaveStats, trainingStats] = await Promise.all([
            getData('/leave/api/stats'),
            getData('/training/api/stats')
        ]);
        
        // Leave Status Chart
        const leaveCtx = document.getElementById('leaveChart');
        if (leaveCtx) {
            const colors = getChartColors();
            new Chart(leaveCtx, {
                type: 'doughnut',
                data: {
                    labels: ['Pending', 'Approved', 'Rejected'],
                    datasets: [{
                        data: [leaveStats.pending, leaveStats.approved, leaveStats.rejected],
                        backgroundColor: [colors.warning, colors.success, colors.danger]
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: {
                                color: colors.text
                            }
                        }
                    }
                }
            });
        }
        
        // Training Enrollment Chart
        const trainingCtx = document.getElementById('trainingChart');
        if (trainingCtx) {
            const colors = getChartColors();
            new Chart(trainingCtx, {
                type: 'bar',
                data: {
                    labels: ['Total', 'Upcoming', 'Ongoing', 'Completed'],
                    datasets: [{
                        label: 'Training Programs',
                        data: [trainingStats.total, trainingStats.upcoming, trainingStats.ongoing, trainingStats.completed],
                        backgroundColor: [colors.primary, colors.info, colors.warning, colors.success]
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                color: colors.text
                            },
                            grid: {
                                color: colors.grid
                            }
                        },
                        x: {
                            ticks: {
                                color: colors.text
                            },
                            grid: {
                                color: colors.grid
                            }
                        }
                    },
                    plugins: {
                        legend: {
                            display: false
                        }
                    }
                }
            });
        }
    } catch (error) {
        console.error('Error loading charts:', error);
    }
}

async function loadPendingApprovals() {
    try {
        const [pendingLeaves, pendingAttendance] = await Promise.all([
            getData('/leave/api/requests?status=pending'),
            getData('/attendance/api/requests?status=pending')
        ]);
        
        // Update badges
        document.getElementById('leavesBadge').textContent = pendingLeaves.length;
        document.getElementById('attendanceBadge').textContent = pendingAttendance.length;
        
        // Load pending leaves table
        loadPendingLeavesTable(pendingLeaves);
        
        // Load pending attendance table
        loadPendingAttendanceTable(pendingAttendance);
    } catch (error) {
        console.error('Error loading pending approvals:', error);
    }
}

function loadPendingLeavesTable(leaves) {
    const container = document.getElementById('pendingLeavesTable');
    
    if (leaves.length === 0) {
        container.innerHTML = '<p class="text-muted text-center py-3">No pending leave requests</p>';
        return;
    }
    
    let html = `
        <div class="table-responsive">
            <table class="table table-hover">
                <thead>
                    <tr>
                        <th>Employee</th>
                        <th>Leave Type</th>
                        <th>Dates</th>
                        <th>Days</th>
                        <th>Reason</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
    `;
    
    leaves.forEach(leave => {
        html += `
            <tr>
                <td>${leave.employee_name}</td>
                <td><span class="badge bg-info">${leave.leave_type}</span></td>
                <td><small>${formatDate(leave.start_date)} to ${formatDate(leave.end_date)}</small></td>
                <td>${leave.days_count}</td>
                <td><small>${leave.reason.substring(0, 50)}...</small></td>
                <td>
                    <button class="btn btn-sm btn-success" onclick="approveLeave(${leave.id})">
                        <i class="bi bi-check"></i>
                    </button>
                    <button class="btn btn-sm btn-danger" onclick="rejectLeave(${leave.id})">
                        <i class="bi bi-x"></i>
                    </button>
                </td>
            </tr>
        `;
    });
    
    html += '</tbody></table></div>';
    container.innerHTML = html;
}

function loadPendingAttendanceTable(requests) {
    const container = document.getElementById('pendingAttendanceTable');
    
    if (requests.length === 0) {
        container.innerHTML = '<p class="text-muted text-center py-3">No pending attendance requests</p>';
        return;
    }
    
    let html = `
        <div class="table-responsive">
            <table class="table table-hover">
                <thead>
                    <tr>
                        <th>Employee</th>
                        <th>Date</th>
                        <th>Original Status</th>
                        <th>Requested</th>
                        <th>Reason</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
    `;
    
    requests.forEach(req => {
        html += `
            <tr>
                <td>${req.employee_name}</td>
                <td>${formatDate(req.attendance_date)}</td>
                <td><span class="badge bg-danger">${req.original_status}</span></td>
                <td><span class="badge bg-success">${req.requested_status}</span></td>
                <td><small>${req.reason.substring(0, 50)}...</small></td>
                <td>
                    <button class="btn btn-sm btn-success" onclick="approveAttendance(${req.id})">
                        <i class="bi bi-check"></i>
                    </button>
                    <button class="btn btn-sm btn-danger" onclick="rejectAttendance(${req.id})">
                        <i class="bi bi-x"></i>
                    </button>
                </td>
            </tr>
        `;
    });
    
    html += '</tbody></table></div>';
    container.innerHTML = html;
}

// Quick approve/reject functions
async function approveLeave(id) {
    try {
        await putData(`/leave/api/requests/${id}`, { action: 'approve' });
        showAlert('Leave request approved successfully', 'success');
        loadPendingApprovals();
    } catch (error) {
        showAlert('Failed to approve leave request', 'danger');
    }
}

async function rejectLeave(id) {
    try {
        await putData(`/leave/api/requests/${id}`, { action: 'reject' });
        showAlert('Leave request rejected', 'info');
        loadPendingApprovals();
    } catch (error) {
        showAlert('Failed to reject leave request', 'danger');
    }
}

async function approveAttendance(id) {
    try {
        await putData(`/attendance/api/requests/${id}`, { action: 'approve' });
        showAlert('Attendance request approved successfully', 'success');
        loadPendingApprovals();
    } catch (error) {
        showAlert('Failed to approve attendance request', 'danger');
    }
}

async function rejectAttendance(id) {
    try {
        await putData(`/attendance/api/requests/${id}`, { action: 'reject' });
        showAlert('Attendance request rejected', 'info');
        loadPendingApprovals();
    } catch (error) {
        showAlert('Failed to reject attendance request', 'danger');
    }
}
