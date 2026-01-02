import time
import psutil
import random
import uuid
import os
import requests
import logging

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
NODE_ID = str(uuid.uuid4())[:8]
NODE_TYPE = "GPU_WORKER"

# Support K8s Service Discovery or Localhost
CONTROLLER_URL = os.getenv("CONTROLLER_URL", "http://localhost:8000/api/heartbeat")

class MockROCmDriver:
    """
    Simulates AMD Instinct MI300X GPU & Infinity Fabric (RDMA).
    """
    def __init__(self):
        self.gpu_name = "AMD Instinct MI300X"
        self.memory_total_gb = 192

    def get_metrics(self):
        temp_c = random.randint(45, 90)
        
        # Simulating RDMA Fabric Status (Critical for RCCL)
        fabric_status = "Healthy"
        if random.random() > 0.95: 
            fabric_status = "Degraded" # 5% chance of network degradation
            
        return {
            "gpu_name": self.gpu_name,
            "temperature_c": temp_c,
            "utilization_pct": random.choice([0, 10, 99, 100]),
            "memory_used_gb": round(random.uniform(10, self.memory_total_gb), 2),
            "memory_total_gb": self.memory_total_gb,
            # --- RDMA METRICS (For the "Networking" requirement) ---
            "rdma_throughput_gbs": random.randint(200, 400), # 400G is standard
            "fabric_status": fabric_status,
            # -------------------------------------------------------
            "status": "Healthy" if temp_c < 85 else "Overheating"
        }

def run_agent():
    logger.info(f"Starting AI Node Agent [ID: {NODE_ID}]...")
    logger.info(f"Connecting to Controller at: {CONTROLLER_URL}")
    rocm = MockROCmDriver()
    
    while True:
        try:
            payload = {
                "node_id": NODE_ID,
                "node_type": NODE_TYPE,
                "timestamp": time.time(),
                "host_metrics": {
                    "cpu_usage_pct": psutil.cpu_percent(),
                    "ram_usage_pct": psutil.virtual_memory().percent
                },
                "gpu_metrics": rocm.get_metrics()
            }
            
            requests.post(CONTROLLER_URL, json=payload, timeout=2)
            logger.info(f"Heartbeat Sent: Temp={payload['gpu_metrics']['temperature_c']}C | Fabric={payload['gpu_metrics']['fabric_status']}")
            
        except Exception as e:
            logger.error(f"Controller Unreachable: {e}")
            
        time.sleep(2)

if __name__ == "__main__":
    run_agent()