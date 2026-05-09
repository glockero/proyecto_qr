document.addEventListener("DOMContentLoaded", () => {
    const requiredQrKeys = ["UID", "Zona", "Sector", "VIP", "Marca", "Modelo", "Theme"];

    const scannerPanel = document.getElementById("scanner-panel");
    const machinePanel = document.getElementById("machine-panel");
    const successPanel = document.getElementById("success-panel");
    const statusBox = document.getElementById("scanner-status");
    const submitStatus = document.getElementById("submit-status");
    const summaryContent = document.getElementById("machine-summary-content");
    const successId = document.getElementById("success-id");
    const startButton = document.getElementById("btn-start-scanner");
    const retryButton = document.getElementById("btn-retry-scanner");
    const scanAnotherButton = document.getElementById("btn-scan-another");
    const assistanceButtons = Array.from(document.querySelectorAll(".assistance-btn"));

    let html5QrCode = null;
    let scannerActive = false;
    let currentMachine = null;

    function setStatus(message, type = "info") {
        statusBox.className = `alert alert-${type} mb-3`;
        statusBox.textContent = message;
    }

    function setSubmitMessage(message, type = "info") {
        submitStatus.innerHTML = `<div class="alert alert-${type} mb-0">${escapeHtml(message)}</div>`;
    }

    function escapeHtml(value) {
        return String(value ?? "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#039;");
    }

    function showScannerPanel() {
        scannerPanel.classList.remove("d-none");
        machinePanel.classList.add("d-none");
        successPanel.classList.add("d-none");
        retryButton.classList.add("d-none");
        submitStatus.innerHTML = "";
        currentMachine = null;
        enableAssistanceButtons(true);
        setStatus("Presione iniciar para activar la cámara.", "info");
    }

    function showMachinePanel() {
        scannerPanel.classList.add("d-none");
        machinePanel.classList.remove("d-none");
        successPanel.classList.add("d-none");
        submitStatus.innerHTML = "";
        enableAssistanceButtons(true);
    }

    function showSuccessPanel(id) {
        scannerPanel.classList.add("d-none");
        machinePanel.classList.add("d-none");
        successPanel.classList.remove("d-none");
        successId.textContent = `#${id}`;
    }

    function enableAssistanceButtons(enabled) {
        assistanceButtons.forEach((button) => {
            button.disabled = !enabled;
        });
    }

    function validateQrPayload(payload) {
        if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
            throw new Error("El QR debe contener un objeto JSON.");
        }

        const missingKeys = requiredQrKeys.filter((key) => payload[key] === undefined || payload[key] === null || String(payload[key]).trim() === "");
        if (missingKeys.length > 0) {
            throw new Error(`QR inválido. Faltan datos: ${missingKeys.join(", ")}`);
        }
    }

    function mapQrToBackend(payload) {
        return {
            uid: String(payload.UID).trim(),
            zona: String(payload.Zona).trim(),
            sector: String(payload.Sector).trim(),
            vip: String(payload.VIP).trim(),
            marca: String(payload.Marca).trim(),
            modelo: String(payload.Modelo).trim(),
            theme: String(payload.Theme).trim(),
        };
    }

    function renderMachineSummary(machine) {
        const fields = [
            ["UID", machine.uid],
            ["Zona", machine.zona],
            ["Sector", machine.sector],
            ["VIP", machine.vip],
            ["Marca", machine.marca],
            ["Modelo", machine.modelo],
            ["Theme", machine.theme],
        ];

        summaryContent.innerHTML = fields
            .map(([label, value]) => `
                <div class="col-12 col-sm-6">
                    <div class="machine-field">
                        <span class="machine-field-label">${escapeHtml(label)}</span>
                        <span class="machine-field-value">${escapeHtml(value)}</span>
                    </div>
                </div>
            `)
            .join("");
    }

    async function getPreferredCameraConfig() {
        try {
            const cameras = await Html5Qrcode.getCameras();
            if (!cameras || cameras.length === 0) {
                return { facingMode: "environment" };
            }

            const backCamera = cameras.find((camera) => {
                const label = (camera.label || "").toLowerCase();
                return label.includes("back") || label.includes("rear") || label.includes("environment") || label.includes("trasera");
            });

            const selectedCamera = backCamera || cameras[cameras.length - 1];
            return { deviceId: { exact: selectedCamera.id } };
        } catch (error) {
            return { facingMode: "environment" };
        }
    }

    async function stopScanner() {
        if (!html5QrCode || !scannerActive) {
            return;
        }

        try {
            await html5QrCode.stop();
            await html5QrCode.clear();
        } catch (error) {
            console.warn("No se pudo detener el escáner", error);
        } finally {
            scannerActive = false;
        }
    }

    async function startScanner() {
        if (!window.Html5Qrcode) {
            setStatus("No se pudo cargar la librería html5-qrcode. Revise la conexión a internet.", "danger");
            retryButton.classList.remove("d-none");
            return;
        }

        startButton.disabled = true;
        retryButton.classList.add("d-none");
        setStatus("Solicitando acceso a la cámara...", "info");

        try {
            if (!html5QrCode) {
                html5QrCode = new Html5Qrcode("qr-reader");
            }

            const cameraConfig = await getPreferredCameraConfig();
            const config = {
                fps: 10,
                qrbox: (viewfinderWidth, viewfinderHeight) => {
                    const size = Math.floor(Math.min(viewfinderWidth, viewfinderHeight) * 0.78);
                    return { width: size, height: size };
                },
                aspectRatio: 1,
            };

            await html5QrCode.start(cameraConfig, config, onQrSuccess, () => {});
            scannerActive = true;
            setStatus("Cámara activa. Apunte al QR pegado en la máquina.", "success");
        } catch (error) {
            scannerActive = false;
            console.error(error);
            setStatus("No se pudo iniciar la cámara. Use HTTPS, acepte permisos y revise que otra app no esté usando la cámara.", "danger");
            retryButton.classList.remove("d-none");
        } finally {
            startButton.disabled = false;
        }
    }

    async function onQrSuccess(decodedText) {
        await stopScanner();

        try {
            const payload = JSON.parse(decodedText);
            validateQrPayload(payload);
            currentMachine = mapQrToBackend(payload);
            renderMachineSummary(currentMachine);
            showMachinePanel();
        } catch (error) {
            console.error(error);
            setStatus(error.message || "QR inválido. Debe contener JSON con los datos de la máquina.", "danger");
            retryButton.classList.remove("d-none");
            scannerPanel.classList.remove("d-none");
        }
    }

    async function sendAssistanceRequest(tipoAsistencia) {
        if (!currentMachine) {
            setSubmitMessage("Primero debe escanear una máquina válida.", "danger");
            return;
        }

        enableAssistanceButtons(false);
        setSubmitMessage("Registrando solicitud...", "info");

        try {
            const response = await fetch("/procesar_solicitud", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    ...currentMachine,
                    tipo_asistencia: tipoAsistencia,
                }),
            });

            const data = await response.json().catch(() => ({ success: false, message: "Respuesta inválida del servidor" }));
            if (!response.ok || !data.success) {
                throw new Error(data.message || "No se pudo registrar la solicitud");
            }

            showSuccessPanel(data.id);
        } catch (error) {
            console.error(error);
            setSubmitMessage(error.message || "Error enviando la solicitud", "danger");
            enableAssistanceButtons(true);
        }
    }

    startButton.addEventListener("click", startScanner);
    retryButton.addEventListener("click", async () => {
        await stopScanner();
        showScannerPanel();
        startScanner();
    });
    scanAnotherButton.addEventListener("click", async () => {
        await stopScanner();
        showScannerPanel();
    });

    assistanceButtons.forEach((button) => {
        button.addEventListener("click", () => sendAssistanceRequest(button.dataset.tipo));
    });
});
