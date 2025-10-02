import pandas as pd
import re
import os

# Define la ruta al archivo de Excel
ruta_excel_original = os.path.join(r"C:\Users\USER\Desktop\AutomatizacionesPython\actas_pdf_descargadas", "orden_del_dia_concejodebello.xlsx")
ruta_excel_limpio = os.path.join(r"C:\Users\USER\Desktop\AutomatizacionesPython\actas_pdf_descargadas", "orden_del_dia_limpio_concejodebello.xlsx")

# Carga el archivo de Excel
try:
    df_original = pd.read_excel(ruta_excel_original)
    
    # Lista para guardar los nuevos datos limpios
    nuevos_datos = []

    # Expresión regular para encontrar los puntos numerados del 1 al 99
    # Esta expresión regular busca un número seguido de un punto y el texto que lo acompaña,
    # hasta que encuentra otro número con un punto o el final del texto.
    patron_puntos = re.compile(r'(\d+\.\s+.*?)(?=\d+\.|\Z)', re.DOTALL)
    
    for index, row in df_original.iterrows():
        orden_del_dia_texto = str(row['orden_del_dia'])
        nombre_archivo = row['nombre_archivo']
        
        # Busca todos los puntos del orden del día
        puntos = patron_puntos.findall(orden_del_dia_texto)
        
        if puntos:
            for punto in puntos:
                # Limpia el texto de saltos de línea y espacios innecesarios
                punto_limpio = ' '.join(punto.split()).strip()
                # Elimina el texto que no corresponde a la agenda
                if "VERIFICACIÓN DEL QUÓRUM" not in punto_limpio.upper() and "APROBACIÓN DEL ORDEN DEL DÍA" not in punto_limpio.upper():
                    nuevos_datos.append({
                        "nombre_archivo": nombre_archivo,
                        "orden_del_dia_punto": punto_limpio
                    })
        else:
            # Si no encuentra puntos numerados, agrega el texto original como un solo ítem
            nuevos_datos.append({
                "nombre_archivo": nombre_archivo,
                "orden_del_dia_punto": ' '.join(orden_del_dia_texto.split()).strip()
            })

    # Crea un nuevo DataFrame con los datos limpios
    df_limpio = pd.DataFrame(nuevos_datos)

    # Guarda el nuevo DataFrame en un archivo de Excel
    df_limpio.to_excel(ruta_excel_limpio, index=False)
    print("El archivo de Excel ha sido limpiado y reorganizado con éxito.")
    print(f"Nuevo archivo creado: {ruta_excel_limpio}")

except FileNotFoundError:
    print(f"Error: No se encontró el archivo en la ruta: {ruta_excel_original}. Asegúrate de que el nombre sea correcto.")
except Exception as e:
    print(f"Ocurrió un error al procesar el archivo: {e}")