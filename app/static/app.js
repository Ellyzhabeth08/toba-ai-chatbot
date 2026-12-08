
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
// RIWAYAT PENGUJIAN
// =====================================

const testHistory = JSON.parse(
    localStorage.getItem("toba_halbench_test_history") || "[]"
);

// =====================================
// NAVIGASI 4 FITUR
// =====================================

const navAnalysis = document.getElementById("nav-analysis");
const navDocumentation = document.getElementById("nav-documentation");

const analysisView = document.getElementById("analysis-view");
const documentationView = document.getElementById("documentation-view");

const allViews = [
    chatView,
    dashboardView,
    analysisView,
    documentationView
];

const allNavs = [
    navChat,
    navDashboard,
    navAnalysis,
    navDocumentation
];

function showView(targetView, targetNav) {
    allViews.forEach(view => {
        if (view) view.hidden = true;
    });

    allNavs.forEach(nav => {
        if (nav) nav.classList.remove("active");
    });

    if (targetView) targetView.hidden = false;
    if (targetNav) targetNav.classList.add("active");

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
}

if (navChat) {
    navChat.addEventListener("click", () => {
        showView(chatView, navChat);
    });
}

if (navDashboard) {
    navDashboard.addEventListener("click", () => {
        showView(dashboardView, navDashboard);
        updateDashboard();
        displayGroundTruthDataset();
    });
}

if (navAnalysis) {
    navAnalysis.addEventListener("click", () => {
        showView(analysisView, navAnalysis);
        renderAnalysis();
    });
}

if (navDocumentation) {
    navDocumentation.addEventListener("click", () => {
        showView(documentationView, navDocumentation);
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

        // WAKTU PEMROSESAN

        if (result.duration_seconds !== undefined) {

            const duration = document.createElement("p");
            duration.className = "model-duration";

            const totalSeconds = Math.floor(result.duration_seconds);
            const minutes = Math.floor(totalSeconds / 60);
            const seconds = totalSeconds % 60;

            let formattedDuration = "";

            if (minutes > 0) {
                formattedDuration += minutes + " menit ";
            }

            formattedDuration += seconds + " detik";

            duration.textContent =
                "Waktu pemrosesan: " + formattedDuration;

            card.appendChild(duration);

        }

        // MENAMBAHKAN CARD MODEL

        modelResults.appendChild(card);

    });

}

// =====================================
// PROSES PENGIRIMAN PERTANYAAN
// BACKGROUND JOB + PROGRESS POLLING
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

        modelResults.innerHTML =
            "<p>Pengujian 4 model sedang dimulai...</p>";

        try {

            // =====================================
            // 1. MEMULAI PENGUJIAN
            // =====================================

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

            const jobData = await response.json();

            if (!response.ok) {
                throw new Error(
                    jobData.detail || "Gagal memulai pengujian."
                );
            }

            const jobId = jobData.job_id;

            if (!jobId) {
                throw new Error("ID pengujian tidak ditemukan.");
            }

            modelResults.innerHTML =
                "<p>Pengujian berjalan. " +
                "Mohon tunggu hasil keempat model...</p>";

            // =====================================
            // 2. MEMERIKSA STATUS BACKGROUND JOB
            // =====================================

            let completed = false;

            while (!completed) {

                await new Promise(resolve =>
                    setTimeout(resolve, 2000)
                );

                const statusResponse = await fetch(
                    `/api/chat/status/${jobId}`
                );

                if (!statusResponse.ok) {
                    throw new Error(
                        "Gagal memeriksa status pengujian."
                    );
                }

                const statusData = await statusResponse.json();

                // =====================================
                // JOB SELESAI
                // =====================================

                if (statusData.status === "completed") {

                    completed = true;

                    const data = statusData.result;

                    displayModelResults(data.results);

                    testHistory.push({

                        question: data.question,
                        category: category,
                        results: data.results,
                        knowledge: data.knowledge,
                        date: new Date().toLocaleString("id-ID")

                    });

                    console.log("RIWAYAT AKAN DISIMPAN:", testHistory);

                    localStorage.setItem(
                        "toba_halbench_test_history",
                        JSON.stringify(testHistory)
                    );

                    updateDashboard();

                    resultsSection.scrollIntoView({

                        behavior: "smooth",
                        block: "start"

                    });

                }

                // =====================================
                // JOB GAGAL
                // =====================================

                else if (statusData.status === "failed") {

                    throw new Error(
                        statusData.error ||
                        "Pengujian model gagal."
                    );

                }

                // =====================================
                // JOB MASIH BERJALAN
                // =====================================

                else {

                    modelResults.innerHTML =
                        "<p>Empat model sedang diproses. " +
                        "Hasil akan ditampilkan setelah selesai...</p>";

                }

            }

        } catch (error) {

            modelResults.innerHTML = "";

            const errorMessage = document.createElement("p");
            errorMessage.className = "error-message";

            errorMessage.textContent =
                "Gagal memproses pertanyaan: " +
                error.message;

            modelResults.appendChild(errorMessage);

            console.error("Kesalahan chatbot:", error);

        } finally {

            sendButton.disabled = false;

            sendButton.innerHTML =
                "<span>⌕</span> Analisis Jawaban";

        }

    });

}

// =====================================
// ANALISIS POLA HALUSINASI & METRIK
// =====================================

function renderAnalysis() {

    const container = document.getElementById("analysis-content");

    if (!container) return;

    if (!testHistory || testHistory.length === 0) {
        container.innerHTML = `
            <div class="analysis-empty">
                <span>◈</span>
                <h3>Belum Ada Data Pengujian</h3>
                <p>Silakan lakukan pengujian melalui menu Uji & Komparasi 4 Model.</p>
            </div>
        `;
        return;
    }

    // MENGHITUNG METRIK SETIAP MODEL
    const modelStats = {};

    testHistory.forEach(test => {

        (test.results || []).forEach(result => {

            const name = result.label || result.model || "Model";

            if (!modelStats[name]) {
                modelStats[name] = {
                    total: 0,
                    success: 0,
                    failed: 0,
                    scores: [],
                    times: []
                };
            }

            const stats = modelStats[name];

            stats.total++;

            if (result.status === "success") {
                stats.success++;
            } else {
                stats.failed++;
            }

            // COSINE SIMILARITY
            const evaluation = result.evaluation || {};

            let score = evaluation.cosine_similarity_percentage ??
                        evaluation.cosine_similarity;

            if (score !== null && score !== undefined) {

                score = Number(score);

                if (Number.isFinite(score)) {

                    if (score >= 0 && score <= 1) {
                        score *= 100;
                    }

                    stats.scores.push(score);
                }
            }

            // WAKTU PEMROSESAN
            const duration = Number(
                result.duration_seconds ??
                result.processing_time ??
                result.duration ??
                result.time ??
                0
            );

            if (Number.isFinite(duration) && duration > 0) {
                stats.times.push(duration);
            }

        });

    });

    const models = Object.entries(modelStats).map(([name, stats]) => {

        const avgScore = stats.scores.length
            ? stats.scores.reduce((a, b) => a + b, 0) / stats.scores.length
            : null;

        const avgTime = stats.times.length
            ? stats.times.reduce((a, b) => a + b, 0) / stats.times.length
            : null;

        return {
            name,
            ...stats,
            avgScore,
            avgTime
        };

    });

    const scoredModels = models
        .filter(model => model.avgScore !== null)
        .sort((a, b) => b.avgScore - a.avgScore);

    const totalResponses = models.reduce(
        (sum, model) => sum + model.total, 0
    );

    const totalSuccess = models.reduce(
        (sum, model) => sum + model.success, 0
    );

    const totalFailed = models.reduce(
        (sum, model) => sum + model.failed, 0
    );

    const successRate = totalResponses
        ? (totalSuccess / totalResponses) * 100
        : 0;

    const averageSimilarity = scoredModels.length
        ? scoredModels.reduce((sum, model) => sum + model.avgScore, 0)
            / scoredModels.length
        : null;

    const bestModel = scoredModels[0];

    // WARNA KARTU DAN GRAFIK
    const colors = [
        "#36A2EB",
        "#42C995",
        "#F6C85F",
        "#A78BFA"
    ];

    const formatScore = value =>
        value === null ? "Belum tersedia" : value.toFixed(2) + "%";

    const formatTime = value => {

        if (value === null) return "Belum tersedia";

        if (value >= 60) {
            const minutes = Math.floor(value / 60);
            const seconds = Math.round(value % 60);
            return `${minutes} menit ${seconds} detik`;
        }

        return value.toFixed(2) + " detik";
    };

    // =====================================
    // HTML DASHBOARD ANALISIS
    // =====================================

    container.innerHTML = `

        <div class="analysis-dashboard">

            <!-- JUDUL ANALISIS -->
            <div class="analysis-intro">
                <div class="analysis-intro-icon">▥</div>

                <div>
                    <span class="analysis-eyebrow">
                        HASIL EVALUASI MODEL
                    </span>

                    <h2>Analisis Kinerja Empat Model</h2>

                    <p>
                        Statistik hasil pengujian, cosine similarity, dan waktu pemrosesan
                        model pada dataset wisata Kabupaten Toba. Cosine similarity bukan
                        ukuran langsung kebenaran faktual.
                    </p>
                </div>
            </div>


            <!-- KARTU STATISTIK -->
            <div class="analysis-kpi-grid">

                <div class="analysis-kpi kpi-green">
                    <div class="kpi-icon">▣</div>
                    <div>
                        <span>Total Pengujian</span>
                        <h3>${testHistory.length}</h3>
                        <small>Jumlah kueri yang diuji</small>
                    </div>
                </div>

                <div class="analysis-kpi kpi-blue">
                    <div class="kpi-icon">◈</div>
                    <div>
                        <span>Jumlah Model</span>
                        <h3>${models.length} Model</h3>
                        <small>Model yang dibandingkan</small>
                    </div>
                </div>

                <div class="analysis-kpi kpi-gold">
                    <div class="kpi-icon">↗</div>
                    <div>
                        <span>Rata-rata Cosine Similarity</span>
                        <h3>
                            ${averageSimilarity === null
                                ? "—"
                                : averageSimilarity.toFixed(2) + "%"}
                        </h3>
                        <small>Rata-rata antar-model yang tersedia</small>
                    </div>
                </div>

                <div class="analysis-kpi kpi-purple">
                    <div class="kpi-icon">✓</div>
                    <div>
                        <span>Respons Berhasil</span>
                        <h3>${successRate.toFixed(1)}%</h3>
                        <small>${totalSuccess} berhasil / ${totalFailed} gagal</small>
                    </div>
                </div>

            </div>


            <!-- PERBANDINGAN MODEL -->
            <div class="analysis-main-grid">

                <section class="analysis-panel performance-panel">

                    <div class="analysis-panel-heading">
                        <div class="analysis-heading-icon">▤</div>

                        <div>
                            <h3>Performa Setiap Model</h3>
                            <p>Ringkasan hasil evaluasi masing-masing LLM.</p>
                        </div>
                    </div>

                    <div class="analysis-table-wrap">

                        <table class="analysis-table">

                            <thead>
                                <tr>
                                    <th>Model LLM</th>
                                    <th>Pengujian</th>
                                    <th>Cosine Similarity</th>
                                    <th>Respons</th>
                                </tr>
                            </thead>

                            <tbody>
                                ${models.map((model, index) => `
                                    <tr>
                                        <td>
                                            <span class="analysis-model-dot"
                                                style="background:${colors[index % colors.length]}">
                                            </span>
                                            <strong>${model.name}</strong>
                                        </td>

                                        <td>${model.total}</td>

                                        <td>
                                            <span class="analysis-score-pill"
                                                style="--score-color:${colors[index % colors.length]}">
                                                ${formatScore(model.avgScore)}
                                            </span>
                                        </td>

                                        <td>
                                            ${model.success} berhasil /
                                            ${model.failed} gagal
                                        </td>
                                    </tr>
                                `).join("")}
                            </tbody>

                        </table>

                    </div>

                </section>


                <!-- GRAFIK COSINE SIMILARITY -->
                <section class="analysis-panel similarity-panel">

                    <div class="analysis-panel-heading">
                        <div class="analysis-heading-icon">▥</div>

                        <div>
                            <h3>Perbandingan Cosine Similarity</h3>
                            <p>Tingkat kemiripan jawaban terhadap Ground Truth.</p>
                        </div>
                    </div>

                    <div class="analysis-bar-chart">

                        ${scoredModels.length
                            ? scoredModels.map(model => {

                                const originalIndex = models.indexOf(model);
                                const color = colors[originalIndex % colors.length];

                                return `
                                    <div class="analysis-bar-row">

                                        <div class="analysis-bar-label">
                                            ${model.name}
                                        </div>

                                        <div class="analysis-bar-track">
                                            <div
                                                class="analysis-bar-fill"
                                                style="
                                                    --bar-width:${Math.min(100, Math.max(0, model.avgScore))}%;
                                                    --bar-color:${color};
                                                ">
                                            </div>
                                        </div>

                                        <strong>
                                            ${model.avgScore.toFixed(2)}%
                                        </strong>

                                    </div>
                                `;

                            }).join("")
                            : "<p>Nilai similarity belum tersedia.</p>"
                        }

                    </div>

                    <div class="analysis-chart-axis">
                        <span>0%</span>
                        <span>20%</span>
                        <span>40%</span>
                        <span>60%</span>
                        <span>80%</span>
                        <span>100%</span>
                    </div>

                </section>

            </div>


            <!-- ANALISIS TAMBAHAN -->
            <div class="analysis-lower-grid">


                <!-- WAKTU PEMROSESAN -->
                <section class="analysis-panel time-panel">

                    <div class="analysis-panel-heading">
                        <div class="analysis-heading-icon">◷</div>

                        <div>
                            <h3>Rata-rata Waktu Pemrosesan</h3>
                            <p>Perbandingan durasi respons setiap model.</p>
                        </div>
                    </div>

                    ${models.map((model, index) => {

                        const maxTime = Math.max(
                            ...models
                                .filter(item => item.avgTime !== null)
                                .map(item => item.avgTime),
                            1
                        );

                        const width = model.avgTime === null
                            ? 0
                            : (model.avgTime / maxTime) * 100;

                        return `
                            <div class="analysis-time-row">

                                <span>${model.name}</span>

                                <div class="analysis-time-track">
                                    <div
                                        class="analysis-time-fill"
                                        style="
                                            --time-width:${width}%;
                                            --time-color:${colors[index % colors.length]};
                                        ">
                                    </div>
                                </div>

                                <strong>${formatTime(model.avgTime)}</strong>

                            </div>
                        `;

                    }).join("")}

                </section>


                <!-- KOMPOSISI RESPONS -->
                <section class="analysis-panel response-panel">

                    <div class="analysis-panel-heading">
                        <div class="analysis-heading-icon">◉</div>

                        <div>
                            <h3>Komposisi Hasil Pengujian</h3>
                            <p>Status respons dari seluruh model.</p>
                        </div>
                    </div>

                    <div class="analysis-donut-layout">

                        <div class="analysis-donut"
                            style="--success-angle:${successRate * 3.6}deg">

                            <div>
                                <strong>${successRate.toFixed(1)}%</strong>
                                <span>Berhasil</span>
                            </div>

                        </div>

                        <div class="analysis-donut-legend">

                            <p>
                                <span class="legend-success"></span>
                                Berhasil: ${totalSuccess}
                            </p>

                            <p>
                                <span class="legend-failed"></span>
                                Gagal: ${totalFailed}
                            </p>

                        </div>

                    </div>

                </section>

            </div>


            <!-- TEMUAN ANALISIS -->
            <section class="analysis-panel findings-panel">

                <div class="analysis-panel-heading">

                    <div class="analysis-heading-icon">✦</div>

                    <div>
                        <h3>Temuan Hasil Evaluasi</h3>
                        <p>Ringkasan berdasarkan data pengujian yang tersedia.</p>
                    </div>

                </div>

                <div class="analysis-finding-list">

                    ${
                        bestModel
                        ? `
                            <div class="analysis-finding">
                                <span>01</span>
                                <p>
                                    <strong>${bestModel.name}</strong>
                                    memperoleh rata-rata cosine similarity
                                    tertinggi sebesar
                                    <strong>${bestModel.avgScore.toFixed(2)}%</strong>
                                    pada riwayat pengujian ini.
                                </p>
                            </div>
                        `
                        : ""
                    }

                    <div class="analysis-finding">
                        <span>02</span>
                        <p>
                            Terdapat ${totalSuccess} respons berhasil dan
                            ${totalFailed} respons gagal dari seluruh pengujian model.
                        </p>
                    </div>

                    <div class="analysis-finding">
                        <span>03</span>
                        <p>
                            Cosine similarity menunjukkan kedekatan semantik
                            jawaban dengan Ground Truth, bukan akurasi faktual.
                            Verifikasi faktual memerlukan pemeriksaan fakta acuan secara terpisah.
                        </p>
                    </div>

                </div>

            </section>


            <!-- KESIMPULAN -->
            <section class="analysis-conclusion">

                <div class="conclusion-symbol">✦</div>

                <div class="conclusion-title">
                    <span>KESIMPULAN ANALISIS</span>
                    <h3>Ringkasan Evaluasi Model</h3>
                </div>

                <div class="conclusion-text">

                    ${
                        bestModel
                        ? `
                            Berdasarkan riwayat pengujian yang tersedia,
                            <strong>${bestModel.name}</strong> memperoleh
                            cosine similarity tertinggi sebesar
                            <strong>${bestModel.avgScore.toFixed(2)}%</strong>.
                        `
                        : `
                            Nilai cosine similarity belum tersedia
                            untuk disimpulkan.
                        `
                    }

                </div>

            </section>

        </div>

    `;

}

// =====================================
// MEMPERBARUI DASHBOARD
// =====================================

function updateDashboard() {

    const totalTests = document.getElementById("total-tests");
    const dashboardQuestion = document.getElementById("dashboard-question");
    const dashboardResults = document.getElementById("dashboard-results");
    const groundTruthList = document.getElementById("ground-truth-list");
    const averageScore = document.getElementById("average-score");

    // TOTAL PERTANYAAN
    if (totalTests) {
        totalTests.textContent = testHistory.length;
    }

    // PERTANYAAN TERAKHIR
    if (dashboardQuestion) {
        dashboardQuestion.textContent = testHistory.length
            ? testHistory[testHistory.length - 1].question
            : "Belum ada pertanyaan yang diuji.";
    }

    // RINGKASAN HASIL MODEL
    const modelSummary = {};
    const allScores = [];

    testHistory.forEach(function(test) {

        if (!test.results) return;

        test.results.forEach(function(result) {

            const modelName = result.label || result.model;

            if (!modelSummary[modelName]) {
                modelSummary[modelName] = {
                    total: 0,
                    success: 0,
                    error: 0,
                    scores: []
                };
            }

            modelSummary[modelName].total++;

            // Menyimpan respons pengujian terbaru setiap model
            modelSummary[modelName].latestResult = result;

            if (result.status === "success") {
                modelSummary[modelName].success++;
            } else {
                modelSummary[modelName].error++;
            }

            const evaluation = result.evaluation || {};

            // MENGAMBIL COSINE SIMILARITY SECARA TERPISAH
            const score = evaluation.cosine_similarity_percentage ??
                          evaluation.cosine_similarity;

            if (score !== null && score !== undefined &&
                !isNaN(Number(score))) {

                const numericScore = Number(score);

                // Konversi cosine similarity ke persen jika masih desimal
                const percentage = numericScore <= 1
                    ? numericScore * 100
                    : numericScore;

                modelSummary[modelName].scores.push(percentage);
                allScores.push(percentage);
            }

        });

    });

    // TAMPILKAN TABEL
    if (dashboardResults) {

        dashboardResults.innerHTML = "";

        Object.entries(modelSummary).forEach(function([modelName, data]) {

            const row = document.createElement("tr");

            const modelCell = document.createElement("td");
            modelCell.textContent = modelName;

            const totalCell = document.createElement("td");
            totalCell.textContent = data.total;

            const similarityCell = document.createElement("td");

            if (data.scores.length > 0) {
                const average = data.scores.reduce((a, b) => a + b, 0)
                    / data.scores.length;

                similarityCell.textContent = average.toFixed(2) + "%";
            } else {
                similarityCell.textContent = "Belum dievaluasi";
            }

            const responseCell = document.createElement("td");
            responseCell.textContent =
                data.success + " berhasil / " +
                data.error + " gagal";

            const factualCell = document.createElement("td");
            const latestEvaluation = data.latestResult?.evaluation || {};
            factualCell.textContent = latestEvaluation.factual_verification ||
                "Belum dapat diverifikasi";
            factualCell.title = latestEvaluation.factual_verification_note ||
                "Belum tersedia hasil pemeriksaan fakta.";

            row.appendChild(modelCell);
            row.appendChild(totalCell);
            row.appendChild(similarityCell);
            row.appendChild(responseCell);
            row.appendChild(factualCell);

            dashboardResults.appendChild(row);

        });
    }


    // =====================================
    // MEMPERBARUI 4 KARTU MODEL
    // =====================================

    const modelCardConfigs = [
        { key: "llama", selector: ".llama-card" },
        { key: "qwen", selector: ".qwen-card" },
        { key: "ministral", selector: ".ministral-card" },
        { key: "gemma", selector: ".gemma-card" }
    ];

    function formatDuration(seconds) {
        seconds = Number(seconds);

        if (!Number.isFinite(seconds) || seconds <= 0) {
            return "-";
        }

        if (seconds >= 60) {
            const minutes = Math.floor(seconds / 60);
            const remaining = Math.round(seconds % 60);
            return `${minutes} menit ${remaining} detik`;
        }

        return `${seconds.toFixed(2)} detik`;
    }

    modelCardConfigs.forEach(function (config) {

        const card = document.querySelector(
            "#dashboard-view " + config.selector
        );

        if (!card) return;

        const modelEntry = Object.entries(modelSummary).find(
            ([name]) => name.toLowerCase().includes(config.key)
        );

        if (!modelEntry) return;

        const [modelName, data] = modelEntry;
        const result = data.latestResult || {};
        const evaluation = result.evaluation || {};

        const score = data.scores.length
            ? data.scores.reduce((a, b) => a + b, 0)
                / data.scores.length
            : null;

        // Nama model
        const nameElement = card.querySelector(".model-name");
        if (nameElement) {
            nameElement.textContent = modelName;
        }

        // Skor evaluasi
        const scoreElement = card.querySelector(".model-score");
        if (scoreElement) {
            scoreElement.textContent = score === null
                ? "Belum dievaluasi"
                : score.toFixed(2) + "%";
        }

        // Status respons
        const statusElement = card.querySelector(".model-status");
        if (statusElement) {
            statusElement.textContent =
                result.status === "success"
                    ? "Berhasil"
                    : "Gagal";
        }

        // Isi jawaban model
        const answerElement = card.querySelector(
            ".model-answer-preview"
        );

        if (answerElement) {
            const answer =
                result.answer ??
                result.response ??
                result.output ??
                result.generated_text ??
                result.text ??
                result.content;

            answerElement.textContent =
                typeof answer === "string" && answer.trim()
                    ? answer
                    : "Jawaban tidak tersedia pada data respons.";
        }

        // Waktu pemrosesan
        const duration = Number(
            result.duration_seconds ??
            result.processing_time ??
            result.duration ??
            result.time ??
            0
        );

        const footer = card.querySelectorAll(
            ".model-card-footer span"
        );

        if (footer[0]) {
            footer[0].textContent = score === null
                ? "Belum dievaluasi"
                : "Cosine Similarity: " + score.toFixed(2) + "%";
        }

        if (footer[1]) {
            footer[1].textContent =
                "Latensi: " + formatDuration(duration);
        }

    });


    // =====================================
    // GRAFIK PERBANDINGAN COSINE SIMILARITY
    // =====================================

    const comparisonChart = document.getElementById(
        "model-comparison-chart"
    );

    if (comparisonChart) {

        const chartColors = {
            llama: "#36A2EB",
            gemma: "#42C995",
            qwen: "#F6C85F",
            ministral: "#A78BFA"
        };

        const chartModels = Object.entries(modelSummary)
            .map(([name, data]) => ({
                name,
                average: data.scores.length
                    ? data.scores.reduce((a, b) => a + b, 0)
                        / data.scores.length
                    : null
            }))
            .filter(model => model.average !== null)
            .sort((a, b) => b.average - a.average);

        comparisonChart.innerHTML = "";

        if (chartModels.length === 0) {

            comparisonChart.textContent =
                "Nilai evaluasi belum tersedia.";

        } else {

            const chartWrapper = document.createElement("div");
            chartWrapper.className = "dashboard-score-chart";

            chartModels.forEach(function (model) {

                const row = document.createElement("div");
                row.className = "dashboard-score-row";

                const label = document.createElement("span");
                label.className = "dashboard-score-label";
                label.textContent = model.name;

                const track = document.createElement("div");
                track.className = "dashboard-score-track";

                const fill = document.createElement("div");
                fill.className = "dashboard-score-fill";

                const key = Object.keys(chartColors).find(
                    item => model.name.toLowerCase().includes(item)
                );

                fill.style.width =
                    Math.min(100, Math.max(0, model.average)) + "%";

                fill.style.background =
                    chartColors[key] || "#42C995";

                const value = document.createElement("strong");
                value.textContent = model.average.toFixed(2) + "%";

                track.appendChild(fill);
                row.append(label, track, value);
                chartWrapper.appendChild(row);

            });

            const axis = document.createElement("div");
            axis.className = "dashboard-score-axis";

            ["0%", "20%", "40%", "60%", "80%", "100%"]
                .forEach(function (number) {
                    const tick = document.createElement("span");
                    tick.textContent = number;
                    axis.appendChild(tick);
                });

            chartWrapper.appendChild(axis);
            comparisonChart.appendChild(chartWrapper);

        }
    }


    // =====================================
    // KESIMPULAN EVALUASI
    // =====================================

    const conclusionText = document.querySelector(
        "#dashboard-view .evaluation-conclusion p"
    );

    if (conclusionText) {

        const scoredModels = Object.entries(modelSummary)
            .map(([name, data]) => ({
                name,
                average: data.scores.length
                    ? data.scores.reduce((a, b) => a + b, 0)
                        / data.scores.length
                    : null
            }))
            .filter(model => model.average !== null)
            .sort((a, b) => b.average - a.average);

        if (scoredModels.length > 0) {

            const best = scoredModels[0];

            conclusionText.textContent =
                `${best.name} memperoleh rata-rata cosine similarity ` +
                `tertinggi sebesar ${best.average.toFixed(2)}%. ` +
                `Hasil ini menunjukkan kedekatan semantik jawaban ` +
                `terhadap Ground Truth dan bukan bukti langsung ` +
                `kebenaran faktual.`;

        } else {

            conclusionText.textContent =
                "Nilai evaluasi belum tersedia untuk dibandingkan.";

        }
    }


    // INFORMASI GROUND TRUTH
    if (groundTruthList) {
        groundTruthList.textContent = testHistory.length
            ? "Pertanyaan dan hasil pengujian telah tersimpan selama sesi berlangsung."
            : "Belum ada data pengujian.";
    }

    // SKOR RATA-RATA EVALUASI
    if (averageScore) {

        if (allScores.length > 0) {

            const total = allScores.reduce((a, b) => a + b, 0);
            const average = total / allScores.length;

            averageScore.textContent = average.toFixed(2) + "%";

        } else {
            averageScore.textContent = "Belum dievaluasi";
        }

    }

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
        console.log("DATASET DARI BACKEND:", data);
        console.log("ISI DATASETS:", data.datasets);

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

    if (
        !select ||
        !totalRecords ||
        !totalColumns ||
        !tableHead ||
        !tableBody
    ) {
        return;
    }

    const dataset = groundTruthDatasets[select.value];

    if (!dataset || dataset.length === 0) {

        totalRecords.textContent = "0";
        totalColumns.textContent = "0";

        tableHead.innerHTML = "";
        tableBody.innerHTML =
            "<tr><td>Data tidak tersedia.</td></tr>";

        return;

    }

    const columns = Object.keys(dataset[0]);

    totalRecords.textContent = dataset.length;
    totalColumns.textContent = columns.length;

    // HEADER TABEL

    tableHead.innerHTML = "";

    const headerRow = document.createElement("tr");

    columns.forEach(function (column) {

        const th = document.createElement("th");
        th.textContent = column;

        headerRow.appendChild(th);

    });

    tableHead.appendChild(headerRow);

    // ISI TABEL

    tableBody.innerHTML = "";

    dataset.forEach(function (record) {

        const row = document.createElement("tr");

        columns.forEach(function (column) {

            const cell = document.createElement("td");
            const value = record[column];

            cell.textContent =
                value === null ||
                value === undefined ||
                value === ""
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

    datasetSelect.addEventListener(
        "change",
        displayGroundTruthDataset
    );

}

// =====================================
// MEMUAT DATASET
// =====================================

loadGroundTruthDatasets();


// =====================================
// PENCARIAN GROUND TRUTH
// =====================================

const groundTruthSearchBtn = document.getElementById(
    "ground-truth-search-btn"
);

const groundTruthQuestion = document.getElementById(
    "ground-truth-question"
);

const groundTruthSearchResult = document.getElementById(
    "ground-truth-search-result"
);

function searchGroundTruth() {

    const question = groundTruthQuestion.value.trim();

    if (!question) {
        groundTruthSearchResult.innerHTML =
            "<p>Silakan masukkan pertanyaan terlebih dahulu.</p>";
        return;
    }

    const groundTruth = groundTruthDatasets.ground_truth || [];

    if (groundTruth.length === 0) {
        groundTruthSearchResult.innerHTML =
            "<p>Dataset Ground Truth belum tersedia.</p>";
        return;
    }

    const normalize = text => String(text || "")
        .toLowerCase()
        .replace(/[^\w\s]/g, " ")
        .replace(/\s+/g, " ")
        .trim();

    const query = normalize(question);

    // Menghitung skor kecocokan pertanyaan
    const results = groundTruth
        .map(record => {

            const referenceQuestion = normalize(record.Pertanyaan);

            let score = 0;

            if (referenceQuestion === query) {
                score = 100;
            } else {

                const queryWords = query.split(" ");
                const referenceWords = new Set(
                    referenceQuestion.split(" ")
                );

                const matchedWords = queryWords.filter(word =>
                    word.length > 2 && referenceWords.has(word)
                );

                score = (
                    matchedWords.length /
                    Math.max(queryWords.length, 1)
                ) * 100;
            }

            return { record, score };
        })

        // Hanya menampilkan skor minimal 80%
        .filter(item => item.score >= 80)

        // Mengurutkan dari skor tertinggi
        .sort((a, b) => b.score - a.score)

        .slice(0, 5);

    if (results.length === 0) {
        groundTruthSearchResult.innerHTML = `
            <div class="ground-truth-result-card">
                <p><strong>Ground Truth tidak ditemukan.</strong></p>
                <p>
                    Tidak ditemukan pertanyaan dengan skor kecocokan
                    minimal 80%. Silakan gunakan kata kunci yang lebih spesifik.
                </p>
            </div>
        `;
        return;
    }

    groundTruthSearchResult.innerHTML = `
        <h3>Hasil Pencarian Ground Truth</h3>

        ${results.map(({ record, score }) => `
            <div class="ground-truth-result-card">

                <p><strong>Nama Entitas:</strong>
                    ${record.Nama_Entitas || "-"}
                </p>

                <p><strong>Kategori:</strong>
                    ${record.Kategori || "-"}
                </p>

                <p><strong>Subkategori:</strong>
                    ${record.Subkategori || "-"}
                </p>

                <p><strong>Pertanyaan Referensi:</strong>
                    ${record.Pertanyaan || "-"}
                </p>

                <p><strong>Jawaban Ground Truth:</strong></p>

                <p>${record.Ground_Truth || "Jawaban belum tersedia."}</p>

                <p><strong>Sumber:</strong>
                    ${record.Sumber || "-"}
                </p>

                <small>
                    Skor kecocokan pencarian: ${score.toFixed(1)}%
                </small>

            </div>
        `).join("")}
    `;
}

// Tombol pencarian
if (groundTruthSearchBtn) {
    groundTruthSearchBtn.addEventListener(
        "click",
        searchGroundTruth
    );
}

// Pencarian menggunakan tombol Enter
if (groundTruthQuestion) {
    groundTruthQuestion.addEventListener("keydown", function(event) {
        if (event.key === "Enter") {
            searchGroundTruth();
        }
    });
}
