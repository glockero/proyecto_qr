// static/js/scanner.js

document.addEventListener('DOMContentLoaded', function() {
    const scannerCard = document.getElementById('scanner-card');
    const errorCard = document.getElementById('error-card');
    const machineCard = document.getElementById('machine-card');
    const successCard = document.getElementById('success-card');
    
    const btnStartScanner = document.getElementById('btn-start-scanner');
    const btnRetry = document.getElementById('btn-retry');
    const btnScanAgain = document.getElementById('btn-scan-again');
    const scannerStatus = document.getElementById('scanner-status');
    
    let html5QrcodeScanner = null;
    let currentMachineData = null;

    // Configuración del escáner
    const config = { 
        fps: 10, 
        qrbox: { width: 250, height: 250 },
        aspectRatio: 1.0,
        showTorchButtonIfSupported: true
    };

    function initScanner() {
        // Reset UI
        scannerCard.classList.remove('d-none');
        errorCard.classList.add('d-none');
        machineCard.classList.add('d-none');
        successCard.classList.add('d-none');
        scannerStatus.textContent = "Buscando cámara...";
        btnStartScanner.classList.add('d-none');

        if (!html5QrcodeScanner) {
            html5QrcodeScanner = new Html5Qrcode("qr-reader");
        }

        // Intentar usar la cámara trasera
        html5QrcodeScanner.start(
            { facingMode: "environment" }, 
            config,
            onScanSuccess,
            onScanFailure
        ).then(() => {
            scannerStatus.textContent = "Escaneando...";
        }).catch(err => {
            console.warn("Error al iniciar cámara automáticamente", err);
            scannerStatus.textContent = "No se pudo iniciar la cámara automáticamente.";
            btnStartScanner.classList.remove('d-none');
        });
    }

    btnStartScanner.addEventListener('click', () => {
        initScanner();
    });

    function stopScanner() {
        if (html5QrcodeScanner && html5QrcodeScanner.isScanning) {
            html5QrcodeScanner.stop().catch(err => console.error("Error deteniendo escáner:", err));
        }
    }

    function onScanSuccess(decodedText, decodedResult) {
        stopScanner();
        scannerStatus.textContent = "QR Detectado. Procesando...";
        
        try {
            const data = JSON.parse(decodedText);
            
            // Validar campos mínimos
            if (!data.UID) {
                throw new Error("El QR no contiene UID válido.");
            }

            currentMachineData = data;
            mostrarResumenMaquina(data);

        } catch (error) {
            console.error("Error parseando QR:", error);
            mostrarError();
        }
    }

    function onScanFailure(error) {
        // Ignorar errores de lectura continuos
    }

    function mostrarError() {
        scannerCard.classList.add('d-none');
        errorCard.classList.remove('d-none');
    }

    btnRetry.addEventListener('click', () => {
        initScanner();
    });

    function mostrarResumenMaquina(data) {
        scannerCard.classList.add('d-none');
        machineCard.classList.remove('d-none');

        document.getElementById('res-uid').textContent = data.UID || 'N/A';
        document.getElementById('res-zona').textContent = data.Zona || 'N/A';
        document.getElementById('res-sector').textContent = data.Sector || 'N/A';
        document.getElementById('res-vip').textContent = data.VIP || 'N/A';
        document.getElementById('res-marca').textContent = data.Marca || 'N/A';
        document.getElementById('res-modelo').textContent = data.Modelo || 'N/A';
        document.getElementById('res-theme').textContent = data.Theme || 'N/A';

        // Habilitar botones
        document.querySelectorAll('.btn-asistencia').forEach(btn => {
            btn.disabled = false;
        });
    }

    // Manejo de botones de asistencia
    document.querySelectorAll('.btn-asistencia').forEach(btn => {
        btn.addEventListener('click', function() {
            const tipoAsistencia = this.getAttribute('data-tipo');
            enviarSolicitud(tipoAsistencia);
        });
    });

    function enviarSolicitud(tipoAsistencia) {
        // Deshabilitar todos los botones mientras se envía
        document.querySelectorAll('.btn-asistencia').forEach(btn => {
            btn.disabled = true;
        });

        // Mapear datos al formato del backend
        const payload = {
            uid: currentMachineData.UID,
            zona: currentMachineData.Zona,
            sector: currentMachineData.Sector,
            vip: currentMachineData.VIP,
            marca: currentMachineData.Marca,
            modelo: currentMachineData.Modelo,
            theme: currentMachineData.Theme,
            tipo_asistencia: tipoAsistencia
        };

        fetch('/procesar_solicitud', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                mostrarExito(data.id);
            } else {
                alert("Error al enviar solicitud: " + (data.message || "Error desconocido"));
                // Rehabilitar botones en caso de error
                document.querySelectorAll('.btn-asistencia').forEach(btn => {
                    btn.disabled = false;
                });
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert("Error de conexión al enviar la solicitud.");
            document.querySelectorAll('.btn-asistencia').forEach(btn => {
                btn.disabled = false;
            });
        });
    }

    function mostrarExito(idSolicitud) {
        machineCard.classList.add('d-none');
        successCard.classList.remove('d-none');
        document.getElementById('success-id').textContent = idSolicitud;
        currentMachineData = null;
    }

    btnScanAgain.addEventListener('click', () => {
        initScanner();
    });

    // Iniciar automáticamente si es posible
    initScanner();
});