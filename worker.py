import time
import logging

logger = logging.getLogger(__name__)

def process_job(job_id: str):
    """
    Mock background worker function.
    In production, this would use Celery to pick up jobs and run the Orchestrator.
    """
    logger.info(f"Worker picked up job: {job_id}")
    time.sleep(2)
    logger.info(f"Worker completed job: {job_id}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logger.info("Starting background worker (mock)...")
    while True:
        # Loop to simulate pulling from queue
        time.sleep(5)
