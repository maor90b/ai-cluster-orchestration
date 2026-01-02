import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Server, Activity, Wifi, AlertTriangle, CheckCircle, BarChart3, Thermometer, Cpu } from 'lucide-react';

const API_BASE_URL = 'http://localhost:8000';

const ClusterSummary = ({ stats }) => {
  if (!stats) return null;

  const memoryUsagePercent = stats.total_gpu_memory_gb > 0 
    ? ((stats.used_gpu_memory_gb / stats.total_gpu_memory_gb) * 100).toFixed(1)
    : 0;

  return (
    <div style={{
      background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
      borderRadius: '16px',
      padding: '30px',
      color: 'white',
      marginBottom: '30px',
      boxShadow: '0 8px 16px rgba(0,0,0,0.1)'
    }}>
      <h2 style={{ margin: '0 0 20px 0', fontSize: '24px', fontWeight: 'bold' }}>
        <BarChart3 size={24} style={{ display: 'inline', marginRight: '10px', verticalAlign: 'middle' }} />
        Cluster Overview
      </h2>
      
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
        gap: '20px'
      }}>
        <div style={{ background: 'rgba(255,255,255,0.2)', padding: '15px', borderRadius: '10px' }}>
          <div style={{ fontSize: '14px', opacity: 0.9, marginBottom: '5px' }}>Total Nodes</div>
          <div style={{ fontSize: '32px', fontWeight: 'bold' }}>{stats.total_nodes}</div>
          <div style={{ fontSize: '12px', marginTop: '5px' }}>
            <span style={{ color: '#90EE90' }}>{stats.healthy_nodes} healthy</span>
            {stats.degraded_nodes > 0 && (
              <span style={{ color: '#FFB6C1', marginLeft: '10px' }}>{stats.degraded_nodes} degraded</span>
            )}
          </div>
        </div>

        <div style={{ background: 'rgba(255,255,255,0.2)', padding: '15px', borderRadius: '10px' }}>
          <div style={{ fontSize: '14px', opacity: 0.9, marginBottom: '5px' }}>GPU Memory</div>
          <div style={{ fontSize: '32px', fontWeight: 'bold' }}>
            {stats.used_gpu_memory_gb.toFixed(0)} / {stats.total_gpu_memory_gb.toFixed(0)} GB
          </div>
          <div style={{ fontSize: '12px', marginTop: '5px' }}>{memoryUsagePercent}% utilized</div>
        </div>

        <div style={{ background: 'rgba(255,255,255,0.2)', padding: '15px', borderRadius: '10px' }}>
          <div style={{ fontSize: '14px', opacity: 0.9, marginBottom: '5px' }}>
            <Thermometer size={14} style={{ display: 'inline', marginRight: '5px' }} />
            Avg Temperature
          </div>
          <div style={{ fontSize: '32px', fontWeight: 'bold' }}>
            {stats.average_temperature_c.toFixed(1)}°C
          </div>
          <div style={{ fontSize: '12px', marginTop: '5px' }}>
            {stats.average_temperature_c > 80 ? '⚠️ High' : '✓ Normal'}
          </div>
        </div>

        <div style={{ background: 'rgba(255,255,255,0.2)', padding: '15px', borderRadius: '10px' }}>
          <div style={{ fontSize: '14px', opacity: 0.9, marginBottom: '5px' }}>
            <Cpu size={14} style={{ display: 'inline', marginRight: '5px' }} />
            Avg Utilization
          </div>
          <div style={{ fontSize: '32px', fontWeight: 'bold' }}>
            {stats.average_utilization_pct.toFixed(1)}%
          </div>
          <div style={{ fontSize: '12px', marginTop: '5px' }}>
            {stats.total_rdma_throughput_gbs} Gb/s total RDMA
          </div>
        </div>
      </div>
    </div>
  );
};

const NodeCard = ({ node }) => {
  const gpu = node.gpu_metrics;
  const isHealthy = node.status === 'ONLINE';

  return (
    <div style={{ 
      background: 'white', 
      borderRadius: '12px', 
      padding: '20px', 
      borderLeft: `5px solid ${isHealthy ? '#48bb78' : '#f56565'}`,
      boxShadow: '0 4px 6px rgba(0,0,0,0.1)'
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
        <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 'bold' }}>Node: {node.node_id}</h3>
        {isHealthy ? <CheckCircle size={20} color="#48bb78" /> : <AlertTriangle size={20} color="#f56565" />}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', fontSize: '14px', color: '#4a5568' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Activity size={16} /> Temp: 
          <span style={{ fontWeight: 'bold', color: gpu.temperature_c > 80 ? 'red' : 'inherit' }}>
            {gpu.temperature_c}°C
          </span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Server size={16} /> VRAM: 
          <b>{gpu.memory_used_gb.toFixed(1)} / {gpu.memory_total_gb} GB</b>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Wifi size={16} /> Fabric: 
          <span style={{ 
            padding: '2px 8px', 
            borderRadius: '4px', 
            background: gpu.fabric_status === 'Healthy' ? '#def7ec' : '#fed7d7',
            color: gpu.fabric_status === 'Healthy' ? '#046c4e' : '#c53030',
            fontSize: '12px', fontWeight: 'bold'
          }}>
            {gpu.fabric_status}
          </span>
        </div>
        <div>
           Util: <b>{gpu.utilization_pct}%</b>
        </div>
      </div>
    </div>
  );
};

function App() {
  const [nodes, setNodes] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        // Fetch nodes and stats in parallel
        const [nodesRes, statsRes] = await Promise.all([
          axios.get(`${API_BASE_URL}/api/nodes`).catch(err => {
            console.error("Failed to fetch nodes:", err);
            return { data: [] };
          }),
          axios.get(`${API_BASE_URL}/api/stats`).catch(err => {
            console.error("Failed to fetch stats:", err);
            return { data: null };
          })
        ]);
        
        setNodes(nodesRes.data);
        setStats(statsRes.data);
        setLoading(false);
      } catch (err) {
        console.error("API Error", err);
        setLoading(false);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 2000); // Poll every 2 seconds
    return () => clearInterval(interval);
  }, []);

  return (
    <div style={{ padding: '40px', background: '#f5f7fa', minHeight: '100vh', fontFamily: 'Arial, sans-serif' }}>
      <header style={{ marginBottom: '30px' }}>
        <h1 style={{ color: '#2d3748', margin: 0 }}>🚀 AI Cluster Orchestrator</h1>
        <p style={{ color: '#718096', margin: '5px 0 0 0' }}>Real-time AMD Instinct MI300X Node Discovery</p>
      </header>

      <ClusterSummary stats={stats} />

      {nodes.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '40px', color: '#718096', background: 'white', borderRadius: '12px' }}>
          {loading ? "Connecting to Controller..." : "Waiting for Agents to join..."}
          <br /><br />
          <small>(Run <code style={{ background: '#edf2f7', padding: '2px 6px', borderRadius: '4px' }}>task start-agent</code> in a new terminal)</small>
        </div>
      ) : (
        <>
          <h2 style={{ color: '#2d3748', marginBottom: '20px', fontSize: '20px' }}>
            Node Details ({nodes.length} {nodes.length === 1 ? 'node' : 'nodes'})
          </h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '20px' }}>
            {nodes.map(node => (
              <NodeCard key={node.node_id} node={node} />
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export default App;
