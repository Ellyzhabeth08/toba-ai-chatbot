
// =====================================
// ELEMEN HTML
// =====================================

const userQuestion = document.getElementById("user-question");
const categorySelect = document.getElementById("category-select");
const chatForm = document.getElementById("chat-form");
const sendButton = document.getElementById("send-button");

const resultsSection = document.getElementById("results-section");
const modelResults = document.getElementById("model-results");

const navChat = document.getElementById("nav-chat");
const navDashboard = document.getElementById("nav-dashboard");

const chatView = document.getElementById("chat-view");
const dashboardView = document.getElementById("dashboard-view");


// =====================================
// RIWAYAT PENGUJIAN SEMENTARA
// =====================================

const testHistory = [];


// =====================================
// NAVIGASI HALAMAN
// =====================================

if (navChat && navDashboard && chatView && dashboardView) {

    navChat.addEventListener("click", function () {
        chatView.hidden = false;
        dashboardView.hidden = true;

        navChat.classList.add("active");
        navDashboard.classList.remove("active");
    });

    navDashboard.addEventListener("click", function () {
        chatView.hidden = true;
        dashboardView.hidden = false;

        navDashboard.classList.add("active");
        navChat.classList.remove("active");

        window.scrollTo(0, 0);

        updateDashboard();
    });

}


// =====================================
// KUERI CEPAT
// =====================================

document.querySelectorAll(".query-chip").forEach(function (button) {

    button.addEventListener("click", function () {

        if (!userQuestion) return;

        userQuestion.value = button.dataset.question;
        userQuestion.focus();

    });

});

// =====================================
// MEMBERSIHKAN FORMAT JAWABAN MODEL
// =====================================

function cleanModelAnswer(text) {

    if (!text) {
        return "Jawaban tidak tersedia.";
    }

    return text
        .replace(/&#92;/g, "\\")
        .replace(/&#20;/g, " ")
        .replace(/&#x20;/gi, " ")
        .replace(/&nbsp;/g, " ")
        .replace(/\*\*(.*?)\*\*/gs, "$1")
        .replace(/__(.*?)__/gs, "$1")
        .replace(/^#{1,6}\s*/gm, "")
        .replace(/^\s*[-*+]\s+/gm, "• ")
        .replace(/^\s*---+\s*$/gm, "")
        .replace(/`{1,3}/g, "")
        .trim();
}

// =====================================
// MENAMPILKAN HASIL MODEL
// =====================================

function displayModelResults(results) {

    modelResults.innerHTML = "";

    results.forEach(function (result) {

        const card = document.createElement("div");
        card.className = "model-card";

        const title = document.createElement("h3");
        title.textContent = result.label || result.model;

        const status = document.createElement("p");
        status.className = "model-status";

        if (result.status === "success") {

            status.textContent = "Berhasil";
            status.classList.add("success");

        } else {

            status.textContent = "Gagal";
            status.classList.add("error");

        }

        const answer = document.createElement("p");
        answer.className = "model-answer";

       answer.textContent = cleanModelAnswer(
        result.answer || result.error || "Jawaban tidak tersedia."
    );

        card.appendChild(title);
        card.appendChild(status);
        card.appendChild(answer);

        if (result.duration_seconds !== undefined) {

            const duration = document.createElement("p");
            duration.className = "model-duration";

            duration.textContent =
                "Waktu pemrosesan: " + result.duration_seconds + " detik";

            card.appendChild(duration);

        }

        modelResults.appendChild(card);

    });

}


// =====================================
// PROSES PENGIRIMAN PERTANYAAN
// =====================================

if (chatForm) {

    chatForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const question = userQuestion.value.trim();
        const category = categorySelect.value;

        if (!question) {
            alert("Silakan masukkan pertanyaan terlebih dahulu.");
            return;
        }

        sendButton.disabled = true;
        sendButton.textContent = "Sedang Menganalisis...";

        resultsSection.hidden = false;
        modelResults.innerHTML = "<p>Empat model sedang memproses pertanyaan. Mohon tunggu...</p>";

        try {

            const response = await fetch("/api/chat", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    question: question,
                    category: category
                })

            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "Terjadi kesalahan pada server.");
            }

            displayModelResults(data.results);

            testHistory.push({
                question: data.question,
                category: category,
                results: data.results,
                knowledge: data.knowledge,
                date: new Date().toLocaleString("id-ID")
            });

            updateDashboard();

            resultsSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

        } catch (error) {

            modelResults.innerHTML = "";

            const errorMessage = document.createElement("p");
            errorMessage.className = "error-message";
            errorMessage.textContent = "Gagal memproses pertanyaan: " + error.message;

            modelResults.appendChild(errorMessage);

            console.error("Kesalahan chatbot:", error);

        } finally {

            sendButton.disabled = false;
            sendButton.innerHTML = "<span>⌕</span> Analisis Jawaban";

        }

    });

}


// =====================================
// MEMPERBARUI DASHBOARD
// =====================================

function updateDashboard() {

    const totalTests = document.getElementById("total-tests");
    const dashboardQuestion = document.getElementById("dashboard-question");
    const dashboardResults = document.getElementById("dashboard-results");
    const groundTruthList = document.getElementById("ground-truth-list");

    if (totalTests) {
        totalTests.textContent = testHistory.length;
    }

    if (dashboardQuestion) {

        dashboardQuestion.textContent = testHistory.length
            ? testHistory[testHistory.length - 1].question
            : "Belum ada pertanyaan yang diuji.";

    }

    if (dashboardResults) {

        dashboardResults.innerHTML = "";

        testHistory.forEach(function (test, index) {

            const row = document.createElement("tr");

            const numberCell = document.createElement("td");
            numberCell.textContent = index + 1;

            const questionCell = document.createElement("td");
            questionCell.textContent = test.question;

            const dateCell = document.createElement("td");
            dateCell.textContent = test.date;

            const modelCell = document.createElement("td");
            modelCell.textContent = test.results.length + " model";

            row.appendChild(numberCell);
            row.appendChild(questionCell);
            row.appendChild(dateCell);
            row.appendChild(modelCell);

            dashboardResults.appendChild(row);

        });

    }

    if (groundTruthList) {

        groundTruthList.textContent = testHistory.length
            ? "Data pengujian telah terhubung. Informasi Ground Truth tersedia pada hasil pengujian."
            : "Belum ada data pengujian.";

    }

    const averageScore = document.getElementById("average-score");

    if (averageScore) {
        averageScore.textContent = "Belum dievaluasi";
    }

}


// =====================================
// TOMBOL PENGUJIAN ULANG
// =====================================

const dashboardRetest = document.getElementById("dashboard-retest");

if (dashboardRetest) {

    dashboardRetest.addEventListener("click", function () {

        if (navChat) {
            navChat.click();
        }

        if (userQuestion) {
            userQuestion.focus();
            userQuestion.scrollIntoView({
                behavior: "smooth",
                block: "center"
            });
        }

    });

}


// =====================================
// EKSPLORASI DATASET GROUND TRUTH
// =====================================

let groundTruthDatasets = {};

async function loadGroundTruthDatasets() {

    try {
        const response = await fetch("/api/datasets");

        if (!response.ok) {
            throw new Error("Gagal mengambil dataset.");
        }

        const data = await response.json();

        groundTruthDatasets = data.datasets;

        displayGroundTruthDataset();

    } catch (error) {
        console.error("Kesalahan memuat dataset:", error);
    }
}


// =====================================
// MENAMPILKAN DATASET
// =====================================

function displayGroundTruthDataset() {

    const select = document.getElementById("dataset-select");
    const totalRecords = document.getElementById("dataset-total-records");
    const totalColumns = document.getElementById("dataset-total-columns");
    const tableHead = document.getElementById("ground-truth-table-head");
    const tableBody = document.getElementById("ground-truth-table-body");

    if (!select || !totalRecords || !totalColumns || !tableHead || !tableBody) {
        return;
    }

    const dataset = groundTruthDatasets[select.value];

    if (!dataset || dataset.length === 0) {
        totalRecords.textContent = "0";
        totalColumns.textContent = "0";
        tableHead.innerHTML = "";
        tableBody.innerHTML = "<tr><td>Data tidak tersedia.</td></tr>";
        return;
    }

    const columns = Object.keys(dataset[0]);

    totalRecords.textContent = dataset.length;
    totalColumns.textContent = columns.length;

    // HEADER TABEL
    tableHead.innerHTML = "";

    const headerRow = document.createElement("tr");

    columns.forEach(column => {
        const th = document.createElement("th");
        th.textContent = column;
        headerRow.appendChild(th);
    });

    tableHead.appendChild(headerRow);

    // ISI TABEL
    tableBody.innerHTML = "";

    dataset.forEach(record => {

        const row = document.createElement("tr");

        columns.forEach(column => {

            const cell = document.createElement("td");
            const value = record[column];

            cell.textContent =
                value === null || value === undefined || value === ""
                    ? "—"
                    : value;

            row.appendChild(cell);

        });

        tableBody.appendChild(row);

    });
}


// =====================================
// PILIH DATASET
// =====================================

const datasetSelect = document.getElementById("dataset-select");

if (datasetSelect) {
    datasetSelect.addEventListener("change", displayGroundTruthDataset);
}


// =====================================
// MEMUAT DATASET
// =====================================

loadGroundTruthDatasets();

