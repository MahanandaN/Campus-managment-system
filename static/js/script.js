// ==========================================
// CAMPUS MANAGEMENT SYSTEM
// COMPLETE FRONTEND JAVASCRIPT
// ==========================================


// 1. NAVIGATION
function showSection(sectionId, clickedLink) {

    document.querySelectorAll(".content-section").forEach(section => {
        section.classList.add("hidden");
    });

    const selectedSection = document.getElementById(sectionId);

    if (selectedSection) {
        selectedSection.classList.remove("hidden");
    }

    document.querySelectorAll(".sidebar nav a").forEach(link => {
        link.classList.remove("active");
    });

    if (clickedLink) {
        clickedLink.classList.add("active");
    }

    if (sectionId === "dashboard" || sectionId === "reports") {
        loadComplaints();
    }

    if (sectionId === "notifications") {
        loadNotifications();
    }

    if (sectionId === "analytics") {
        loadAnalytics();
    }
}


// 2. REGISTER COMPLAINT
const complaintForm = document.getElementById("complaintForm");

if (complaintForm) {

    complaintForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const formData = new FormData(this);
        const complaint = Object.fromEntries(formData.entries());

        try {

            const response = await fetch("/api/complaints", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(complaint)
            });

            const result = await response.json();

            if (!response.ok) {
                alert(result.message || "Complaint registration failed.");
                return;
            }

            alert(result.message);

            this.reset();

            await loadComplaints();

        } catch (error) {

            alert("Server connection failed.");
            console.error(error);

        }
    });
}


// 3. LOAD ALL COMPLAINTS
async function loadComplaints() {

    try {

        const response = await fetch("/api/complaints");

        if (!response.ok) {
            throw new Error("Unable to load complaints.");
        }

        const complaints = await response.json();

        displayComplaints(complaints);
        updateStatistics(complaints);

    } catch (error) {

        console.error("Complaint loading error:", error);

    }
}


// 4. DISPLAY COMPLAINTS IN ADMIN TABLE
function displayComplaints(complaints) {

    const table = document.getElementById("complaintTable");

    if (!table) return;

    table.innerHTML = "";

    if (!complaints || complaints.length === 0) {

        table.innerHTML = `
            <tr>
                <td colspan="11">No complaints registered yet.</td>
            </tr>
        `;

        return;
    }

    complaints.forEach(item => {

        const row = document.createElement("tr");

        const values = [
            item.id,
            item.student,
            item.usn,
            item.phone,
            item.department,
            item.category,
            item.registered_date,
            item.assigned_incharge || "Not assigned",
            item.status,
            item.solved_date || "Not solved"
        ];

        values.forEach(value => {

            const cell = document.createElement("td");

            cell.textContent = value ?? "";

            row.appendChild(cell);

        });


        // ADMIN ACTIONS
        const actionCell = document.createElement("td");

        // Domain incharge input
        const inchargeInput = document.createElement("input");

        inchargeInput.type = "text";
        inchargeInput.placeholder = "Incharge name";
        inchargeInput.value = item.assigned_incharge || "";
        inchargeInput.className = "admin-input";


        // Status dropdown
        const statusSelect = document.createElement("select");

        statusSelect.className = "admin-select";

        ["Pending", "In Progress", "Resolved"].forEach(status => {

            const option = document.createElement("option");

            option.value = status;
            option.textContent = status;

            if (status === item.status) {
                option.selected = true;
            }

            statusSelect.appendChild(option);

        });


        // Update button
        const updateButton = document.createElement("button");

        updateButton.textContent = "Update";
        updateButton.type = "button";

        updateButton.addEventListener("click", () => {

            updateComplaint(
                item.id,
                inchargeInput.value,
                statusSelect.value
            );

        });


        // PDF receipt button
        const receiptButton = document.createElement("button");

        receiptButton.textContent = "Download PDF";
        receiptButton.type = "button";

        receiptButton.style.marginTop = "8px";

        receiptButton.addEventListener("click", () => {

            window.open(`/receipt/${item.id}`, "_blank");

        });


        actionCell.appendChild(inchargeInput);
        actionCell.appendChild(statusSelect);
        actionCell.appendChild(updateButton);
        actionCell.appendChild(receiptButton);

        row.appendChild(actionCell);

        table.appendChild(row);

    });
}


// 5. UPDATE COMPLAINT STATUS AND INCHARGE
async function updateComplaint(id, incharge, status) {

    if (!incharge.trim()) {

        alert("Please enter domain incharge name.");

        return;
    }

    try {

        const response = await fetch(`/api/complaints/${id}`, {

            method: "PATCH",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                assigned_incharge: incharge.trim(),
                status: status

            })

        });

        const result = await response.json();

        if (!response.ok) {

            alert(result.message || "Complaint update failed.");

            return;
        }

        alert(result.message);

        await loadComplaints();

        // Refresh analytics if visible
        const analyticsSection = document.getElementById("analytics");

        if (analyticsSection && !analyticsSection.classList.contains("hidden")) {
            loadAnalytics();
        }

    } catch (error) {

        alert("Unable to update complaint.");

        console.error(error);

    }
}


// 6. DASHBOARD STATISTICS
function updateStatistics(complaints) {

    const total = complaints.length;

    const pending = complaints.filter(
        c => c.status === "Pending"
    ).length;

    const progress = complaints.filter(
        c => c.status === "In Progress"
    ).length;

    const resolved = complaints.filter(
        c => c.status === "Resolved"
    ).length;


    const elements = {
        totalCount: total,
        pendingCount: pending,
        progressCount: progress,
        resolvedCount: resolved
    };

    Object.entries(elements).forEach(([id, value]) => {

        const element = document.getElementById(id);

        if (element) {
            element.textContent = value;
        }

    });

}


// 7. STUDENT FEEDBACK
const feedbackForm = document.getElementById("feedbackForm");

if (feedbackForm) {

    feedbackForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const formData = new FormData(this);

        const feedback = Object.fromEntries(formData.entries());

        try {

            const response = await fetch("/api/feedback", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(feedback)

            });

            const result = await response.json();

            alert(result.message);

            if (response.ok && result.success) {

                this.reset();

            }

        } catch (error) {

            alert("Unable to submit feedback.");

            console.error(error);

        }

    });

}


// 8. LOAD STUDENT NOTIFICATIONS
async function loadNotifications() {

    const section = document.getElementById("notifications");

    if (!section) return;

    const container = section.querySelector(".welcome-card");

    if (!container) return;

    container.textContent = "Loading notifications...";

    try {

        const response = await fetch("/api/notifications");

        if (!response.ok) {
            throw new Error("Unable to load notifications.");
        }

        const notifications = await response.json();

        container.innerHTML = "";

        if (!notifications || notifications.length === 0) {

            container.textContent = "No notifications available.";

            return;
        }

        notifications.forEach(item => {

            const card = document.createElement("div");

            card.style.padding = "15px";
            card.style.marginBottom = "12px";
            card.style.borderBottom = "1px solid #555";

            const message = document.createElement("p");

            message.textContent = item.message;

            const details = document.createElement("small");

            details.textContent =
                "USN: " + item.usn +
                " | Date: " + item.created_date;

            card.appendChild(message);
            card.appendChild(details);

            container.appendChild(card);

        });

    } catch (error) {

        container.textContent =
            "Unable to load notifications. Please check the server.";

        console.error("Notification error:", error);

    }
}


// 9. CREATE ANALYTICS SECTION CONTENT
function prepareAnalyticsSection() {

    const section = document.getElementById("analytics");

    if (!section) return;

    if (document.getElementById("categoryChart")) return;

    section.innerHTML = `

        <h2>Analytics & Reports</h2>

        <div class="stats-container">

            <div class="stat-card">
                <h3>Total Complaints</h3>
                <h1 id="analyticsTotal">0</h1>
            </div>

            <div class="stat-card">
                <h3>Pending</h3>
                <h1 id="analyticsPending">0</h1>
            </div>

            <div class="stat-card">
                <h3>In Progress</h3>
                <h1 id="analyticsProgress">0</h1>
            </div>

            <div class="stat-card">
                <h3>Resolved</h3>
                <h1 id="analyticsResolved">0</h1>
            </div>

        </div>

        <div class="welcome-card">

            <h3>Resolution Performance</h3>

            <h1 id="resolutionRate">0%</h1>

            <div style="
                width:100%;
                height:12px;
                background:#444;
                border-radius:10px;
                overflow:hidden;
            ">

                <div id="resolutionBar" style="
                    width:0%;
                    height:100%;
                    background:#d4af37;
                    transition:width 0.5s;
                "></div>

            </div>

            <p>Percentage of complaints successfully resolved.</p>

        </div>

        <div class="stats-container">

            <div class="welcome-card" style="flex:1;min-width:280px;">

                <h3>Category-wise Complaints</h3>

                <div style="height:300px;position:relative;">
                    <canvas id="categoryChart"></canvas>
                </div>

            </div>

            <div class="welcome-card" style="flex:1;min-width:280px;">

                <h3>Department-wise Complaints</h3>

                <div style="height:300px;position:relative;">
                    <canvas id="departmentChart"></canvas>
                </div>

            </div>

        </div>

    `;
}


// 10. LIVE ANALYTICS DASHBOARD
let categoryChartInstance = null;

let departmentChartInstance = null;


async function loadAnalytics() {

    prepareAnalyticsSection();

    try {

        const response = await fetch("/api/analytics");

        if (!response.ok) {

            throw new Error("Could not load analytics.");

        }

        const data = await response.json();


        // Analytics statistics
        const analyticsValues = {

            analyticsTotal: data.total,
            analyticsPending: data.pending,
            analyticsProgress: data.progress,
            analyticsResolved: data.resolved

        };

        Object.entries(analyticsValues).forEach(([id, value]) => {

            const element = document.getElementById(id);

            if (element) {
                element.textContent = value ?? 0;
            }

        });


        // Main dashboard statistics
        const mainValues = {

            totalCount: data.total,
            pendingCount: data.pending,
            progressCount: data.progress,
            resolvedCount: data.resolved

        };

        Object.entries(mainValues).forEach(([id, value]) => {

            const element = document.getElementById(id);

            if (element) {
                element.textContent = value ?? 0;
            }

        });


        // Resolution performance
        const resolutionRate = Number(data.resolution_rate) || 0;

        const rateElement = document.getElementById("resolutionRate");

        const barElement = document.getElementById("resolutionBar");

        if (rateElement) {
            rateElement.textContent = resolutionRate + "%";
        }

        if (barElement) {
            barElement.style.width = resolutionRate + "%";
        }


        // Check Chart.js
        if (typeof Chart === "undefined") {

            console.error("Chart.js is not loaded.");

            return;
        }


        // CATEGORY CHART
        const categoryCanvas = document.getElementById("categoryChart");

        if (categoryCanvas) {

            if (categoryChartInstance) {
                categoryChartInstance.destroy();
            }

            categoryChartInstance = new Chart(categoryCanvas, {

                type: "bar",

                data: {

                    labels: (data.categories || []).map(
                        item => item.category
                    ),

                    datasets: [{

                        label: "Complaints",

                        data: (data.categories || []).map(
                            item => item.count
                        ),

                        backgroundColor: "#d4af37",

                        borderRadius: 6

                    }]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio: false,

                    plugins: {

                        legend: {

                            labels: {
                                color: "#ffffff"
                            }

                        }

                    },

                    scales: {

                        x: {
                            ticks: {
                                color: "#ffffff"
                            }
                        },

                        y: {

                            beginAtZero: true,

                            ticks: {
                                color: "#ffffff",
                                precision: 0
                            }

                        }

                    }

                }

            });

        }


        // DEPARTMENT CHART
        const departmentCanvas = document.getElementById("departmentChart");

        if (departmentCanvas) {

            if (departmentChartInstance) {
                departmentChartInstance.destroy();
            }

            departmentChartInstance = new Chart(departmentCanvas, {

                type: "doughnut",

                data: {

                    labels: (data.departments || []).map(
                        item => item.department
                    ),

                    datasets: [{

                        data: (data.departments || []).map(
                            item => item.count
                        ),

                        backgroundColor: [

                            "#d4af37",
                            "#f0d878",
                            "#a88920",
                            "#8c762f",
                            "#c6a64b",
                            "#e6c85c"

                        ],

                        borderColor: "#171717",

                        borderWidth: 2

                    }]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio: false,

                    plugins: {

                        legend: {

                            position: "bottom",

                            labels: {
                                color: "#ffffff"
                            }

                        }

                    }

                }

            });

        }

    } catch (error) {

        console.error("Analytics error:", error);

        const section = document.getElementById("analytics");

        if (section) {

            const errorMessage = document.createElement("p");

            errorMessage.textContent =
                "Unable to load analytics. Please check the server and API.";

            section.appendChild(errorMessage);

        }

    }

}


// 11. LOAD WHEN PAGE OPENS
document.addEventListener("DOMContentLoaded", function() {

    loadComplaints();

    console.log("Campus Management System Ready!");

});