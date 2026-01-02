#!/bin/bash
set -e # Stop script on first error

# --- 0. CLEANUP TRAP ---
cleanup() {
    echo ""
    echo "🛑 Shutting down demo..."
    kill $(jobs -p) 2>/dev/null || true
    echo "✅ Cleanup complete."
}
trap cleanup EXIT

echo "🚀 Preparing K8s Demo Mode (Kind Version)..."

# --- 1. Setup Cluster ---
if ! kind get clusters | grep -q "kind"; then
    echo "📦 Creating Kind Cluster..."
    kind create cluster
else
    echo "✅ Cluster 'kind' already exists."
    # FIX: Restore the config if the cluster exists but the file is missing
    echo "🔄 Refreshing Kubeconfig..."
    kind export kubeconfig --name kind
fi

# --- 2. Fix Networking ---
echo "🔌 Patching connection for Dev Container..."
# Get the internal IP of the kind container
KIND_IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' kind-control-plane)

# Apply the patch so kubectl talks to the container IP, not localhost
kubectl config set-cluster kind-kind --server=https://$KIND_IP:6443 --insecure-skip-tls-verify=true
kubectl config set-context kind-kind --cluster=kind-kind --user=kind-kind
kubectl config use-context kind-kind

echo "   Connected to Cluster at https://$KIND_IP:6443"

# --- 3. Build & Load Images ---
echo "🏗️  Building Backend Image..."
docker build -f Dockerfile.python -t ai-cluster-backend:latest .

echo "🚚 Loading Image into Cluster (This takes ~10-20s)..."
kind load docker-image ai-cluster-backend:latest

# --- 4. Deploy ---
echo "🚀 Deploying to Kubernetes..."
kubectl apply -f k8s/cluster.yml

# --- 5. Wait for Readiness ---
echo "⏳ Waiting for Backend to be ready..."
# Wait for pods to be created first
sleep 5
kubectl wait --for=condition=ready pod -l app=backend --timeout=90s
kubectl wait --for=condition=ready pod -l app=redis --timeout=90s

# --- 6. AUTOMATED TASKS ---
echo "✅ Infrastructure is READY!"

echo "🔗 Starting Port Forwarding in background..."
kubectl port-forward svc/backend 8000:8000 > /dev/null 2>&1 &
PF_PID=$!
echo "   Forwarding localhost:8000 -> svc/backend:8000 (PID: $PF_PID)"

sleep 3

# --- 7. Start Frontend ---
FRONTEND_DIR="web-dashboard/client"

if [ -d "$FRONTEND_DIR" ]; then
    echo "💻 Starting Frontend Dashboard..."
    cd $FRONTEND_DIR
    
    if [ ! -d "node_modules" ]; then
        echo "   Installing NPM dependencies..."
        npm install --silent
    fi
    
    echo "   Opening Dashboard..."
    echo "---------------------------------------------------"
    echo "🟢 SYSTEM LIVE: Access http://localhost:3000"
    echo "🔴 Press Ctrl+C to stop everything."
    echo "---------------------------------------------------"
    npm start
else
    echo "⚠️  WARNING: Could not find '$FRONTEND_DIR'"
    echo "   Backend is running at http://localhost:8000"
    echo "   (Press Ctrl+C to stop)"
    wait $PF_PID
fi