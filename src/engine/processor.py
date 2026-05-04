import os
import json
import time
import logging
from pathlib import Path
import importlib

# Configuramos logging básico para el Router
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [ROUTER] - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Definimos rutas base
BASE_DIR = Path("/app")
DATA_DIR = BASE_DIR / "data"
PENDING_DIR = DATA_DIR / "jobs" / "pending"

import sys

# Asegurar que el directorio src/engine esté en el path para los imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def main():
    logger.info("=== Enrutador de Director Cuántico Activo ===")
    
    while True:
        try:
            jobs = list(PENDING_DIR.glob("*.json"))
            if jobs:
                jobs.sort(key=lambda x: x.stat().st_mtime)
                for job_path in jobs:
                    job_name = job_path.name.lower()
                    
                    if "test" in job_name:
                        logger.info(f"Delegando '{job_path.name}' al motor de TEST...")
                        import processor_test
                        importlib.reload(processor_test)
                        processor_test.process_job(job_path)
                    else:
                        logger.info(f"Delegando '{job_path.name}' al motor de PRODUCCIÓN...")
                        import processor_production
                        importlib.reload(processor_production)
                        processor_production.process_job(job_path)
            
            time.sleep(5)
        except Exception as e:
            logger.error(f"Error en el ciclo del enrutador: {e}")
            time.sleep(10)

if __name__ == "__main__":
    main()
