# Pinned Python version
FROM python:3.13-bookworm

# --- 1. DISABLE SSL CHECKS GLOBALLY (For Pip) ---
ENV PIP_TRUSTED_HOST="pypi.org files.pythonhosted.org pypi.python.org"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

ARG USERNAME=vscode
ARG USER_UID=1000
ARG USER_GID=$USER_UID

# --- 2. DISABLE SSL CHECKS GLOBALLY (For Curl/Wget) ---
RUN echo "insecure" > /root/.curlrc \
    && echo "check_certificate = off" > /root/.wgetrc

# --- 3. INSTALL OS TOOLS & NODE.JS ---
RUN apt-get update \
    && apt-get install -y sudo curl iproute2 git redis-server nodejs npm \
    && groupadd --gid $USER_GID $USERNAME \
    && useradd --uid $USER_UID --gid $USER_GID -m $USERNAME \
    && echo $USERNAME ALL=\(root\) NOPASSWD:ALL > /etc/sudoers.d/$USERNAME \
    && chmod 0440 /etc/sudoers.d/$USERNAME

# --- 4. INSTALL KUBERNETES TOOLS (Kind & Kubectl) ---
# We use curl -k to bypass SSL checks, just like you did for Task.
RUN echo "⬇️ Installing Kind..." \
    && curl -k -Lo /usr/local/bin/kind https://kind.sigs.k8s.io/dl/v0.20.0/kind-linux-amd64 \
    && chmod +x /usr/local/bin/kind \
    && echo "⬇️ Installing Kubectl..." \
    && curl -k -LO "https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl" \
    && chmod +x kubectl \
    && mv kubectl /usr/local/bin/kubectl

# --- 5. DISABLE SSL CHECKS FOR NPM ---
RUN npm config set strict-ssl false -g

# --- 6. INSTALL TASK (With insecure curl -k) ---
RUN sh -c "$(curl -k --location https://taskfile.dev/install.sh)" -- -b /usr/local/bin

USER $USERNAME

# --- 7. DISABLE SSL CHECKS FOR USER (Curl/Wget) ---
RUN echo "insecure" > /home/vscode/.curlrc \
    && echo "check_certificate = off" > /home/vscode/.wgetrc