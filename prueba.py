import os

# --- CONFIGURACIÓN ---
# 1. La carpeta donde están todos tus PDFs
carpeta_actas = r"C:\Users\USER\Desktop\Matrix\AutomatizacionesPython\actas_pdf_descargadas"

# 2. Define aquí la regla de estandarización que usaste en Excel.
# Por ejemplo, si cambiaste " nro " por " no ", sería así:
parte_a_cambiar = "-nro-"
parte_nueva = "-no-" # Asegúrate de que esta sea tu regla real

# 3. MODO DE PRUEBA: True solo mostrará los cambios, False los ejecutará.
# ¡COMIENZA SIEMPRE CON True!
dry_run = True

# --- LÓGICA DEL AGENTE ---
print(f"--- Iniciando Sincronización en modo {'PRUEBA' if dry_run else 'EJECUCIÓN'} ---")
print(f"Directorio objetivo: {carpeta_actas}")
print(f"Regla: Cambiar '{parte_a_cambiar}' por '{parte_nueva}'\n")

# Obtenemos la lista de todos los archivos en la carpeta
try:
    archivos_en_carpeta = os.listdir(carpeta_actas)
    renombrados_count = 0

    for nombre_viejo in archivos_en_carpeta:
        # Solo procesamos archivos que contienen la parte a cambiar y son PDFs
        if parte_a_cambiar in nombre_viejo and nombre_viejo.endswith(".pdf"):
            nombre_nuevo = nombre_viejo.replace(parte_a_cambiar, parte_nueva)
            
            # Creamos las rutas completas
            ruta_vieja = os.path.join(carpeta_actas, nombre_viejo)
            ruta_nueva = os.path.join(carpeta_actas, nombre_nuevo)
            
            print(f"Detectado: {nombre_viejo}")
            print(f"  -> Nuevo: {nombre_nuevo}\n")
            
            if not dry_run:
                try:
                    os.rename(ruta_vieja, ruta_nueva)
                    renombrados_count += 1
                except Exception as e:
                    print(f"*** ERROR al renombrar {nombre_viejo}: {e} ***")

    if dry_run:
        print("--- Modo de prueba finalizado. No se realizaron cambios. ---")
        print("--- Si los cambios son correctos, cambia 'dry_run' a False y ejecuta de nuevo. ---")
    else:
        print(f"--- Sincronización completada. {renombrados_count} archivos fueron renombrados. ---")

except FileNotFoundError:
    print(f"*** ERROR: No se encontró el directorio: {carpeta_actas} ***")