document.addEventListener("DOMContentLoaded", () => {
    const alertBox = document.getElementById("estado-alerta");
    const buttons = Array.from(document.querySelectorAll(".estado-btn"));

    function showAlert(message, type = "success") {
        if (!alertBox) {
            window.alert(message);
            return;
        }

        alertBox.className = `alert alert-${type} mb-4`;
        alertBox.textContent = message;
        alertBox.classList.remove("d-none");
    }

    async function updateStatus(button) {
        const id = button.dataset.id;
        const estado = button.dataset.estado;
        const originalText = button.textContent;

        button.disabled = true;
        button.textContent = "Procesando...";

        try {
            const response = await fetch("/actualizar_estado", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ id, estado }),
            });

            const data = await response.json().catch(() => ({ success: false, message: "Respuesta inválida del servidor" }));
            if (!response.ok || !data.success) {
                throw new Error(data.message || "No se pudo actualizar el estado");
            }

            showAlert("Estado actualizado correctamente. Refrescando...", "success");
            setTimeout(() => window.location.reload(), 700);
        } catch (error) {
            console.error(error);
            showAlert(error.message || "Error actualizando el estado", "danger");
            button.disabled = false;
            button.textContent = originalText;
        }
    }

    buttons.forEach((button) => {
        button.addEventListener("click", () => updateStatus(button));
    });
});
