import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import re
import time
import os
import unicodedata

# --- CONFIGURACIÓN DE MISIÓN FINAL ---
url_base_actas = "https://concejodebello.gov.co/tema/normatividad/actas"
base_dominio = "https://concejodebello.gov.co"

# MORFEO: Sin límites. El programa buscará hasta el final.
MAX_PAGINAS_A_PROCESAR = 100 
# MORFEO: El filtro de la misión original ha sido restaurado.
ANIO_MINIMO_REQUERIDO = 2024

CARPETA_PDFS = "actas_pdf_descargadas"
if not os.path.exists(CARPETA_PDFS):
    os.makedirs(CARPETA_PDFS)

todas_las_actas = []
pagina_actual_numero = 1

print("Iniciando Misión Final: Extracción Total de Activos Relevantes...")

# --- FUNCIONES AUXILIARES ---

def despejar_popups_genericos(page):
    """
    Función para manejar los pop-ups comunes (redirección y cookies).
    """
    # Lógica para el pop-up de redirección
    redirect_modal_locator = page.locator('div[role="dialog"]:has-text("Esta apunto de ser redirigido")')
    if redirect_modal_locator.is_visible(timeout=1000):
        print("    Pop-up de REDIRECCIÓN detectado. Neutralizando...")
        accept_button = redirect_modal_locator.locator('button:has-text-matches("Aceptar", "i")')
        if accept_button.is_visible(timeout=1000):
            accept_button.click(force=True)
            redirect_modal_locator.wait_for(state='hidden', timeout=10000)
            return True

    cookie_modal_locator = page.locator("nosune-shared-alert-cookies")
    if cookie_modal_locator.is_visible(timeout=1000):
        print("    Pop-up de COOKIES detectado. Neutralizando...")
        accept_button = cookie_modal_locator.locator('button:has-text-matches("Aceptar", "i")')
        if accept_button.is_visible(timeout=1000):
            accept_button.click(force=True)
            cookie_modal_locator.wait_for(state='hidden', timeout=10000)
            return True
    return False

def slugify(text):
    """
    Convierte un texto en un 'slug' amigable para nombres de archivo.
    """
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')
    text = re.sub(r'[^\w\s-]', '', text).strip().lower()
    text = re.sub(r'[-\s]+', '-', text)
    return text

# --- PROCESO PRINCIPAL DE AUTOMATIZACIÓN ---

try:
    with sync_playwright() as p:
        # --- FASE 1: NAVEGACIÓN Y RECOLECCIÓN ---
        print(f"\n--- FASE 1: Rastreando todos los sectores en busca de objetivos... ---")
        browser = p.chromium.launch(headless=True) 
        page = browser.new_page()
        
        print("Estableciendo conexión...")
        page.goto(url_base_actas, wait_until='domcontentloaded', timeout=60000)
        print("Conexión establecida.")
        
        page.wait_for_selector('div.norm-row', state='visible', timeout=20000)

        while pagina_actual_numero <= MAX_PAGINAS_A_PROCESAR:
            print(f"\n--- Analizando Página: {pagina_actual_numero} ---")
            time.sleep(2)
            html_content = page.content()
            soup = BeautifulSoup(html_content, 'html.parser')
            contenedores_actas = soup.find_all('div', class_='norm-row')
            
            if not contenedores_actas:
                print("AVISO: No se encontraron contenedores de actas.")
                break

            actas_relevantes_en_pagina = 0
            for contenedor in contenedores_actas:
                enlace_acta_tag = contenedor.select_one('a.norm__name')
                if enlace_acta_tag:
                    titulo_acta = enlace_acta_tag.text.strip()
                    match_year = re.search(r'\d{4}', titulo_acta)
                    anio_acta = int(match_year.group(0)) if match_year else 0

                    if anio_acta >= ANIO_MINIMO_REQUERIDO:
                        actas_relevantes_en_pagina += 1
                        if not any(acta['titulo'] == titulo_acta for acta in todas_las_actas):
                            ruta_relativa_acta = enlace_acta_tag.get('href')
                            url_completa_acta = urljoin(base_dominio, ruta_relativa_acta)
                            print(f"    Objetivo relevante localizado: {titulo_acta}")
                            todas_las_actas.append({"titulo": titulo_acta, "url": url_completa_acta, "anio": anio_acta})
            
            # Si en una página (después de la primera) no se encuentra NADA relevante, asumimos que hemos llegado al final.
            if actas_relevantes_en_pagina == 0 and pagina_actual_numero > 1:
                print("No se encontraron más objetivos relevantes. Finalizando fase de reconocimiento.")
                break

            siguiente_btn_locator = page.locator('a[ng-click*="\'next\'"]')
            if siguiente_btn_locator.is_visible(timeout=5000):
                print(f"\nNavegando al siguiente sector ({pagina_actual_numero + 1})...")
                page.evaluate("document.querySelector('a[ng-click*=\"\\'next\\'\"]').click()")
                print("    Meditando...")
                time.sleep(5)
            else:
                print("Fin de los sectores detectado. No hay más páginas.")
                break
            
            pagina_actual_numero += 1
            
        browser.close()

        print(f"\n--- Recolección Finalizada. {len(todas_las_actas)} objetivos totales fijados para extracción. ---")

        # --- FASE 2: DESCARGA DE PDFs ---
        if not todas_las_actas:
             print("\nNo se encontraron actas para descargar. Misión completada.")
        else:
            print("\n--- FASE 2: Iniciando protocolo de descarga masiva ---")
            browser_descarga = p.chromium.launch(headless=True) # Operación silenciosa

            for i, acta in enumerate(todas_las_actas):
                print(f"\nExtrayendo activo {i+1}/{len(todas_las_actas)}: {acta['titulo']}")
                page_descarga = browser_descarga.new_page()
                
                try:
                    page_descarga.goto(acta['url'], wait_until='domcontentloaded', timeout=30000)
                    
                    unavailable_modal_locator = page_descarga.locator('div[role="dialog"]:has-text("contenido que busca no se encuentra disponible")')
                    if unavailable_modal_locator.is_visible(timeout=3000):
                        print("    Guardián 'Contenido no disponible' detectado. Activo inaccesible.")
                        continue

                    start_time = time.time()
                    pdf_encontrado = False
                    while time.time() - start_time < 20:
                        despejar_popups_genericos(page_descarga)
                        
                        pdf_link_locator = page_descarga.locator('a[href$=".pdf" i]').first
                        
                        if pdf_link_locator.is_visible(timeout=500):
                            pdf_download_url = pdf_link_locator.get_attribute('href')
                            if pdf_download_url:
                                pdf_url_completa = urljoin(base_dominio, pdf_download_url)
                                response_pdf = requests.get(pdf_url_completa, stream=True, timeout=60)
                                response_pdf.raise_for_status()

                                nombre_archivo_base = f"{acta['anio']}-{slugify(acta['titulo'])}"
                                ruta_completa_descarga = os.path.join(CARPETA_PDFS, f"{nombre_archivo_base}.pdf")
                                
                                with open(ruta_completa_descarga, 'wb') as f_pdf:
                                    f_pdf.write(response_pdf.content)
                                print(f"    ✅ ÉXITO: Descargado como '{os.path.basename(ruta_completa_descarga)}'")
                                pdf_encontrado = True
                                break
                        
                        time.sleep(0.5)

                    if not pdf_encontrado:
                         print(f"    ❌ AVISO: El enlace del PDF nunca se hizo visible para '{acta['titulo']}'.")

                except Exception as e:
                    print(f"    ❌ ERROR (Inesperado) al procesar '{acta['titulo']}': {e}")
                finally:
                    page_descarga.close()
            
            browser_descarga.close()

except Exception as e:
    print(f"\nError catastrófico en la misión: {e}")

print("\nMisión finalizada.")
