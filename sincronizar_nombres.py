import os

# --- CONFIGURACIÓN ---
# La carpeta donde están todos tus PDFs a limpiar.
carpeta_actas = r"C:\Users\USER\Desktop\Matrix\AutomatizacionesPython\actas_pdf_descargadas"

# Define aquí las reglas de limpieza. Se aplicarán en orden.
# Basado en tu ejemplo: "2024-acta-nro-007..." se convirtió en "2024-acta-007..."
# Esto sugiere que "-nro-" se reemplaza por "-" y "-del-" por "-de-".
reglas_de_limpieza = [
    ("-nro-", "-"),
    ("-del-", "-de-")
    # Si tienes otras reglas, añádelas aquí.
]

# MODO DE PRUEBA: True solo mostrará los cambios, False los ejecutará.
dry_run = True

# --- LÓGICA DEL AGENTE ---
print(f"--- Iniciando Agente de Limpieza en modo {'PRUEBA' if dry_run else 'EJECUCIÓN'} ---")

try:
    archivos_en_carpeta = os.listdir(carpeta_actas)
    renombrados_count = 0
    for nombre_viejo in archivos_en_carpeta:
        if nombre_viejo.endswith('.pdf'):
            nombre_limpio = nombre_viejo
            for parte_vieja, parte_nueva in reglas_de_limpieza:
                nombre_limpio = nombre_limpio.replace(parte_vieja, parte_nueva)

            if nombre_limpio != nombre_viejo:
                ruta_vieja = os.path.join(carpeta_actas, nombre_viejo)
                ruta_nueva = os.path.join(carpeta_actas, nombre_limpio)
                
                print(f"\nDetectado: {nombre_viejo}")
                print(f"  -> Limpio: {nombre_limpio}")
                
                if not dry_run:
                    try:
                        os.rename(ruta_vieja, ruta_nueva)
                        renombrados_count += 1
                    except Exception as e:
                        print(f"  ❌ ERROR al renombrar: {e}")

    if dry_run:
        print("\n--- Modo de prueba finalizado. No se realizaron cambios. ---")
    else:
        print(f"\n--- Limpieza completada. {renombrados_count} archivos fueron renombrados. ---")
except Exception as e:
    print(f"❌ Ocurrió un error: {e}")