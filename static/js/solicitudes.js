// static/js/solicitudes.js

document.addEventListener('DOMContentLoaded', function() {
    const botonesEstado = document.querySelectorAll('.btn-estado');

    botonesEstado.forEach(btn => {
        btn.addEventListener('click', function() {
            const idSolicitud = this.getAttribute('data-id');
            const nuevoEstado = this.getAttribute('data-estado');
            
            // Confirmación opcional
            if (nuevoEstado === 'CANCELADA') {
                if (!confirm("¿Está seguro que desea cancelar esta solicitud?")) {
                    return;
                }
            }

            actualizarEstado(idSolicitud, nuevoEstado, this);
        });
    });

    function actualizarEstado(id, estado, boton) {
        // Deshabilitar botón durante la petición
        const originalHtml = boton.innerHTML;
        boton.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Guardando...';
        boton.disabled = true;

        fetch('/actualizar_estado', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ id: id, estado: estado })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                // Recargar la página para ver los cambios reflejados en la tabla
                location.reload();
            } else {
                alert("Error: " + (data.message || "No se pudo actualizar el estado."));
                boton.innerHTML = originalHtml;
                boton.disabled = false;
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert("Error de conexión al servidor.");
            boton.innerHTML = originalHtml;
            boton.disabled = false;
        });
    }
});