import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import re
import time
import os
import unicodedata

# -----------------------------------------------------------------------------
# |                        PANEL DE MANDO DE LA MISIÓN                        |
# -----------------------------------------------------------------------------
# | Director, modifica estos parámetros para definir el objetivo de cada      |
# | incursión en la Matrix.                                                   |
# -----------------------------------------------------------------------------

# --- OBJETIVO POR RANGO DE AÑOS ---
# Define el rango de años de los activos que te interesan.
ANIO_MINIMO_REQUERIDO = 2025
ANIO_MAXIMO_REQUERIDO = 2025

# --- FILTRO AVANZADO POR RANGO DE NÚMERO DE ACTA ---
# Define un "corredor" específico de actas para un ataque quirúrgico.
# IMPORTANTE: Para desactivar este filtro, pon ambos valores en 0.
NUMERO_MINIMO_ACTA = 66
NUMERO_MAXIMO_ACTA = 66 # Nuevo control para definir el final del rango

# --- BASE DE OPERACIONES (CARPETA DE DESCARGA) ---
# Nombra la carpeta donde se almacenarán los activos extraídos.
# El programa la creará si no existe, justo al lado de este script.
CARPETA_PDFS = "actas_2025_66"

# --- LÍMITE DE EXPLORACIÓN ---
# Máximo de páginas a explorar para evitar bucles infinitos en la Matrix.
MAX_PAGINAS_A_PROCESAR = 250

# -----------------------------------------------------------------------------
# |                    FIN DEL PANEL DE MANDO DE LA MISIÓN                    |
# -----------------------------------------------------------------------------


# --- CONFIGURACIÓN DEL SISTEMA (NO TOCAR LA LÓGICA INTERNA) ---
url_base_actas = "https://concejodebello.gov.co/tema/normatividad/actas"
base_dominio = "https://concejodebello.gov.co"
if not os.path.exists(CARPETA_PDFS):
    os.makedirs(CARPETA_PDFS)
todas_las_actas_relevantes = []

print("Iniciando Misión Configurable...")
print(f"Objetivo: Años [{ANIO_MINIMO_REQUERIDO}-{ANIO_MAXIMO_REQUERIDO}]")
if NUMERO_MINIMO_ACTA > 0 and NUMERO_MAXIMO_ACTA > 0:
    print(f"Filtro de Precisión: Actas en el rango [{NUMERO_MINIMO_ACTA}-{NUMERO_MAXIMO_ACTA}]")
elif NUMERO_MINIMO_ACTA > 0:
    print(f"Filtro Adicional: A partir del Acta Nro. {NUMERO_MINIMO_ACTA}")

# --- FUNCIONES AUXILIARES (TÁCTICAS MAESTRAS) ---
def despejar_popups(page):
    unavailable_modal_locator = page.locator('div[role="dialog"]:has-text("contenido que busca no se encuentra disponible")')
    if unavailable_modal_locator.is_visible(timeout=2000):
        print("    Guardián 'Contenido no disponible' detectado. Neutralizando...")
        accept_button = unavailable_modal_locator.locator('button:has-text("Aceptar")')
        if accept_button.is_visible():
            accept_button.click(force=True)
        return 'unavailable'
    redirect_modal_locator = page.locator('div[role="dialog"]:has-text("Esta apunto de ser redirigido")')
    if redirect_modal_locator.is_visible(timeout=1000):
        print("    Guardián 'Redirección' detectado. Neutralizando...")
        accept_button = redirect_modal_locator.locator('button:has-text-matches("Aceptar", "i")')
        if accept_button.is_visible(timeout=1000):
            accept_button.click(force=True)
            redirect_modal_locator.wait_for(state='hidden', timeout=10000)
            return 'cleared'
    cookie_modal_locator = page.locator("nosune-shared-alert-cookies")
    if cookie_modal_locator.is_visible(timeout=1000):
        print("    Guardián 'Cookies' detectado. Neutralizando...")
        accept_button = cookie_modal_locator.locator('button:has-text-matches("Aceptar", "i")')
        if accept_button.is_visible(timeout=1000):
            accept_button.click(force=True)
            cookie_modal_locator.wait_for(state='hidden', timeout=10000)
            return 'cleared'
    return 'none'

def slugify(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')
    text = re.sub(r'[^\w\s-]', '', text).strip().lower()
    text = re.sub(r'[-\s]+', '-', text)
    return text

# --- PROCESO PRINCIPAL DE LA MISIÓN ---

try:
    with sync_playwright() as p:
        print("\n--- FASE 1: Recolectando URLs de objetivos... ---")
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url_base_actas, wait_until='domcontentloaded', timeout=60000)
        page.wait_for_selector('div.norm-row', state='visible', timeout=20000)
        despejar_popups(page)

        pagina_actual_numero = 1
        mision_cumplida = False
        while pagina_actual_numero <= MAX_PAGINAS_A_PROCESAR and not mision_cumplida:
            print(f"\n--- Analizando Sector: {pagina_actual_numero} ---")
            html_content = page.content()
            soup = BeautifulSoup(html_content, 'html.parser')
            contenedores_actas = soup.find_all('div', class_='norm-row')
            
            if not contenedores_actas:
                print("No se encontraron más contenedores. Fin del reconocimiento.")
                break

            found_any_on_page = False
            for contenedor in contenedores_actas:
                enlace_acta_tag = contenedor.select_one('a.norm__name')
                if enlace_acta_tag:
                    found_any_on_page = True
                    titulo_acta = enlace_acta_tag.text.strip()
                    match_year = re.search(r'(\d{4})', titulo_acta)
                    anio_acta = int(match_year.group(1)) if match_year else 0
                    
                    es_relevante = False
                    if ANIO_MINIMO_REQUERIDO <= anio_acta <= ANIO_MAXIMO_REQUERIDO:
                        match_numero = re.search(r'NRO\.\s*(\d+)', titulo_acta, re.IGNORECASE)
                        numero_acta = int(match_numero.group(1)) if match_numero else -1

                        # --- LÓGICA DEL INSTINTO DEL CAZADOR ---
                        # Si ya hemos encontrado objetivos y este es más antiguo que el mínimo,
                        # sabemos que hemos salido del terreno de caza.
                        if NUMERO_MINIMO_ACTA > 0 and numero_acta > 0 and numero_acta < NUMERO_MINIMO_ACTA and len(todas_las_actas_relevantes) > 0:
                            print(f"    Instinto activado: Acta Nro. {numero_acta} está fuera del rango inferior. Misión de recolección completada.")
                            mision_cumplida = True
                            break # Rompe el bucle de esta página

                        # Lógica de filtrado normal
                        if NUMERO_MINIMO_ACTA > 0 and NUMERO_MAXIMO_ACTA > 0:
                            if NUMERO_MINIMO_ACTA <= numero_acta <= NUMERO_MAXIMO_ACTA:
                                es_relevante = True
                        elif NUMERO_MINIMO_ACTA > 0:
                            if numero_acta >= NUMERO_MINIMO_ACTA:
                                es_relevante = True
                        else: # Sin filtro de número
                            es_relevante = True

                    if es_relevante:
                        ruta_relativa_acta = enlace_acta_tag.get('href')
                        url_completa_acta = urljoin(base_dominio, ruta_relativa_acta)
                        print(f"    (+) Objetivo RELEVANTE localizado: {titulo_acta}")
                        todas_las_actas_relevantes.append({"titulo": titulo_acta, "url": url_completa_acta})
            
            if mision_cumplida:
                break # Rompe el bucle de paginación

            if not found_any_on_page and pagina_actual_numero > 1:
                print("Página vacía detectada. Fin de la paginación.")
                break
            
            if pagina_actual_numero == MAX_PAGINAS_A_PROCESAR:
                print("Límite máximo de páginas alcanzado.")
                break

            print("Navegando al siguiente sector...")
            try:
                page.evaluate("document.querySelector('a[ng-click*=\"\\'next\\'\"]').click()")
                time.sleep(5)
                pagina_actual_numero += 1
            except Exception:
                print("No se pudo navegar al siguiente sector. Fin de la paginación.")
                break
            
        browser.close()

        print(f"\n--- Recolección Finalizada. {len(todas_las_actas_relevantes)} objetivos fijados para extracción. ---")

        if not todas_las_actas_relevantes:
            print("\nMisión completada. No se encontraron activos que cumplieran los criterios.")
        else:
            print("\n--- FASE 2: Iniciando protocolo de extracción ---")
            browser_descarga = p.chromium.launch(headless=True)
            for i, acta in enumerate(todas_las_actas_relevantes):
                print(f"\nExtrayendo activo {i+1}/{len(todas_las_actas_relevantes)}: {acta['titulo']}")
                page_descarga = browser_descarga.new_page()
                try:
                    page_descarga.goto(acta['url'], wait_until='domcontentloaded', timeout=30000)
                    guardian_status = despejar_popups(page_descarga)
                    if guardian_status == 'unavailable':
                        print("    El activo no está disponible. Continuando con el siguiente.")
                        continue
                    start_time = time.time()
                    pdf_encontrado = False
                    while time.time() - start_time < 30:
                        despejar_popups(page_descarga)
                        pdf_link_locator = page_descarga.locator('a[href$=".pdf" i]').first
                        if pdf_link_locator.is_visible(timeout=500):
                            pdf_download_url = pdf_link_locator.get_attribute('href')
                            if pdf_download_url:
                                pdf_url_completa = urljoin(base_dominio, pdf_download_url)
                                response_pdf = requests.get(pdf_url_completa, timeout=60)
                                response_pdf.raise_for_status()
                                match_year_dl = re.search(r'(\d{4})', acta['titulo'])
                                anio_str = str(match_year_dl.group(1)) if match_year_dl else "SIN-ANIO"
                                nombre_archivo_base = f"{anio_str}-{slugify(acta['titulo'])}"
                                ruta_completa_descarga = os.path.join(CARPETA_PDFS, f"{nombre_archivo_base}.pdf")
                                with open(ruta_completa_descarga, 'wb') as f_pdf:
                                    f_pdf.write(response_pdf.content)
                                print(f"    ✅ ÉXITO: Activo '{os.path.basename(ruta_completa_descarga)}' asegurado.")
                                pdf_encontrado = True
                                break
                        time.sleep(0.5)
                    if not pdf_encontrado:
                        raise PlaywrightTimeoutError(f"El enlace del PDF nunca se materializó.")
                except PlaywrightTimeoutError as e:
                    print(f"    ❌ ERROR (Timeout): {e} No se pudo asegurar el activo.")
                except Exception as e:
                    print(f"    ❌ ERROR (Inesperado): {e}. No se pudo asegurar el activo.")
                finally:
                    page_descarga.close()
            browser_descarga.close()
except Exception as e:
    print(f"\nError catastrófico en la misión: {e}")

print("\nMisión finalizada.")
