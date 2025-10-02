import os
import re
import sqlite3
from thefuzz import process
import pdfplumber

# --- CONFIGURACIÓN ---
carpeta_actas = r"C:\Users\USER\Desktop\Matrix\AutomatizacionesPython\actas_pdf_descargadas"
ruta_bd = r"C:\Users\USER\Desktop\Matrix\Base de datos\concejo_bello.db"

# --- Agente de Procesamiento (Sin cambios) ---
def procesar_un_acta(ruta_completa_pdf, acta_id, conexion):
    # (Esta función es la misma que ya tienes, funciona a la perfección)
    print(f"\n--- Iniciando procesamiento del Acta ID: {acta_id} ---")
    try:
        texto_completo_acta = ""
        with pdfplumber.open(ruta_completa_pdf) as pdf:
            for pagina in pdf.pages:
                texto_pagina = pagina.extract_text(x_tolerance=2)
                if texto_pagina:
                    texto_completo_acta += texto_pagina + "\n"
        
        patron = re.compile(r"^HONORABLE (CONCEJAL|CONCEJALA) (.*)", re.MULTILINE)
        nombres_del_pdf = [nombre.strip() for _, nombre in patron.findall(texto_completo_acta)]
        concejales_unicos_pdf = sorted(list(set(nombres_del_pdf)))
        print(f"✅ Se identificaron {len(concejales_unicos_pdf)} concejales únicos en el PDF.")

        if not concejales_unicos_pdf:
            print("ℹ️ No se encontraron intervenciones de concejales en esta acta.")
            return

        cursor = conexion.cursor()
        cursor.execute("SELECT id_concejal, nombre FROM Concejales")
        lista_maestra_concejales = {nombre: id_concejal for id_concejal, nombre in cursor.fetchall()}
        
        registros_nuevos = 0
        for nombre_pdf in concejales_unicos_pdf:
            mejor_match, score = process.extractOne(nombre_pdf, lista_maestra_concejales.keys())
            if score >= 90:
                nombre_correcto = mejor_match
                concejal_id = lista_maestra_concejales[nombre_correcto]
                
                cursor.execute("SELECT 1 FROM Intervenciones WHERE id_acta = ? AND id_concejal = ?", (acta_id, concejal_id))
                if not cursor.fetchone():
                    cursor.execute("INSERT INTO Intervenciones (id_acta, id_concejal) VALUES (?, ?)", (acta_id, concejal_id))
                    registros_nuevos += 1
        
        conexion.commit()
        print(f"✅ Misión completada para Acta ID {acta_id}. {registros_nuevos} nuevas intervenciones registradas.")
    except Exception as e:
        print(f"❌ Error procesando {os.path.basename(ruta_completa_pdf)}: {e}")

# --- Agente Supervisor v2 (Despliegue Total) ---
def supervisor():
    print("--- INICIANDO MISIÓN DE DESPLIEGUE TOTAL ---")
    try:
        conexion = sqlite3.connect(ruta_bd)
        cursor = conexion.cursor()

        # --- ¡NUEVA LÓGICA! ---
        # El agente ahora crea su propia lista de objetivos escaneando la carpeta
        lista_de_archivos = [f for f in os.listdir(carpeta_actas) if f.endswith('.pdf')]
        print(f"✅ Se han identificado {len(lista_de_archivos)} objetivos en el directorio.")

        for nombre_archivo in lista_de_archivos:
            ruta_completa_pdf = os.path.join(carpeta_actas, nombre_archivo)
            
            cursor.execute("SELECT rowid FROM Actas WHERE nombre_archivo_estandarizado = ?", (nombre_archivo,))
            resultado = cursor.fetchone()
            
            if resultado:
                acta_id = resultado[0]
                procesar_un_acta(ruta_completa_pdf, acta_id, conexion)
            else:
                print(f"\n⚠️  ADVERTENCIA: No se encontró registro para '{nombre_archivo}' en la base de datos. Se omitirá.")
                
        conexion.close()
        print("\n--- MISIÓN DE DESPLIEGUE TOTAL COMPLETADA ---")
    except Exception as e:
        print(f"❌ Ocurrió un error general en el Supervisor: {e}")

# --- Ejecutar la misión ---
if __name__ == "__main__":
    supervisor()