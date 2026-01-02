from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import time
import json
import os
import redis
import logging
from contextlib import contextmanager

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Cluster Orchestrator", version="1.0.0")

# --- ENABLE CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Redis Configuration ---
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_SERVICE_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

# Create Redis connection pool for better performance and concurrency
redis_pool = redis.ConnectionPool(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    decode_responses=True,
    max_connections=50,
    retry_on_timeout=True
)

def get_redis_client():
    """Get a Redis client from the connection pool."""
    return redis.Redis(connection_pool=redis_pool)

@contextmanager
def redis_operation():
    """Context manager for Redis operations with error handling."""
    r = get_redis_client()
    try:
        yield r
    except redis.ConnectionError as e:
        logger.error(f"Redis connection error: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Storage service unavailable"
        )
    except redis.TimeoutError as e:
        logger.error(f"Redis timeout error: {e}")
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Storage service timeout"
        )
    except Exception as e:
        logger.error(f"Redis operation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Storage operation failed"
        )

# Test Redis connection on startup
try:
    r = get_redis_client()
    r.ping()
    logger.info(f"Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")
except Exception as e:
    logger.warning(f"Redis connection test failed: {e}. Some features may be unavailable.")

# --- Data Models ---
class GPUMetrics(BaseModel):
    gpu_name: str
    temperature_c: int
    utilization_pct: int
    memory_used_gb: float
    memory_total_gb: float = 192.0  # Default for MI300X
    rdma_throughput_gbs: int 
    fabric_status: str       
    status: str

class NodeHeartbeat(BaseModel):
    node_id: str
    node_type: str
    timestamp: float
    host_metrics: dict
    gpu_metrics: GPUMetrics

class JobRequest(BaseModel):
    image_name: str
    required_gpus: int

class ClusterStats(BaseModel):
    total_nodes: int
    healthy_nodes: int
    degraded_nodes: int
    total_gpu_memory_gb: float
    used_gpu_memory_gb: float
    average_temperature_c: float
    average_utilization_pct: float
    total_rdma_throughput_gbs: int

# --- API Endpoints ---
@app.get("/")
async def health_check():
    """Health check endpoint that verifies Redis connectivity."""
    try:
        r = get_redis_client()
        r.ping()
        redis_status = "Connected"
    except Exception as e:
        logger.warning(f"Health check: Redis ping failed: {e}")
        redis_status = f"Disconnected: {str(e)}"
    
    return {
        "status": "Operational",
        "storage": redis_status,
        "timestamp": time.time()
    }

@app.post("/api/heartbeat")
async def receive_heartbeat(heartbeat: NodeHeartbeat):
    """Receive and store node heartbeat."""
    key = f"node:{heartbeat.node_id}"
    data = heartbeat.dict()
    data['last_seen'] = time.time()
    
    try:
        with redis_operation() as r:
            # TTL = 60s (Auto-delete dead nodes)
            r.set(key, json.dumps(data), ex=60)
        logger.debug(f"Heartbeat received from node {heartbeat.node_id}")
        return {"command": "continue", "node_id": heartbeat.node_id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error processing heartbeat: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process heartbeat"
        )

@app.get("/api/nodes")
async def get_cluster_status():
    """Get status of all active nodes in the cluster."""
    active_nodes = []
    
    try:
        with redis_operation() as r:
            # Use scan_iter instead of keys() for better performance with many nodes
            for key in r.scan_iter(match="node:*", count=100):
                try:
                    node_data = r.get(key)
                    if node_data:
                        node = json.loads(node_data)
                        # Logic: If fabric is degraded, mark node as 'NETWORK_ERROR'
                        if node['gpu_metrics']['fabric_status'] != 'Healthy':
                            node['status'] = 'NETWORK_ERROR'
                        else:
                            node['status'] = 'ONLINE'
                        active_nodes.append(node)
                except (json.JSONDecodeError, KeyError) as e:
                    logger.warning(f"Error parsing node data from {key}: {e}")
                    continue
    except HTTPException:
        raise
    
    logger.info(f"Retrieved status for {len(active_nodes)} nodes")
    return active_nodes

@app.get("/api/stats", response_model=ClusterStats)
async def get_cluster_stats():
    """Get aggregate cluster statistics."""
    try:
        with redis_operation() as r:
            nodes = []
            # Use scan_iter for scalability
            for key in r.scan_iter(match="node:*", count=100):
                try:
                    node_data = r.get(key)
                    if node_data:
                        nodes.append(json.loads(node_data))
                except (json.JSONDecodeError, KeyError):
                    continue
            
            if not nodes:
                return ClusterStats(
                    total_nodes=0,
                    healthy_nodes=0,
                    degraded_nodes=0,
                    total_gpu_memory_gb=0.0,
                    used_gpu_memory_gb=0.0,
                    average_temperature_c=0.0,
                    average_utilization_pct=0.0,
                    total_rdma_throughput_gbs=0
                )
            
            # Calculate aggregate statistics
            healthy_count = sum(1 for n in nodes if n.get('gpu_metrics', {}).get('fabric_status') == 'Healthy')
            degraded_count = len(nodes) - healthy_count
            
            # Get GPU metrics
            gpu_metrics = [n.get('gpu_metrics', {}) for n in nodes]
            
            total_memory = sum(m.get('memory_total_gb', 0) for m in gpu_metrics)
            used_memory = sum(m.get('memory_used_gb', 0) for m in gpu_metrics)
            
            temps = [m.get('temperature_c', 0) for m in gpu_metrics if m.get('temperature_c')]
            avg_temp = sum(temps) / len(temps) if temps else 0.0
            
            utils = [m.get('utilization_pct', 0) for m in gpu_metrics if m.get('utilization_pct') is not None]
            avg_util = sum(utils) / len(utils) if utils else 0.0
            
            total_rdma = sum(m.get('rdma_throughput_gbs', 0) for m in gpu_metrics)
            
            stats = ClusterStats(
                total_nodes=len(nodes),
                healthy_nodes=healthy_count,
                degraded_nodes=degraded_count,
                total_gpu_memory_gb=round(total_memory, 2),
                used_gpu_memory_gb=round(used_memory, 2),
                average_temperature_c=round(avg_temp, 1),
                average_utilization_pct=round(avg_util, 1),
                total_rdma_throughput_gbs=total_rdma
            )
            
            logger.info(f"Cluster stats: {stats.total_nodes} nodes, {stats.healthy_nodes} healthy")
            return stats
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error calculating cluster stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to calculate cluster statistics"
        )

if __name__ == "__main__":
    import uvicorn
    logger.info("Starting AI Cluster Orchestrator server...")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_config=None)
