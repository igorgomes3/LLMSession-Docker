#!/bin/bash
set -e

DISPLAY_PORT=":99"

# Use environment variable for session dir or default to user home
SESSION_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/LLMSession"

echo "--- Starting LLM Session Service (Production) ---"

# ----------------------------------------------------------------------
# 1. CLEANUP: Remove Chrome Singleton Locks & Xvfb Locks
# ----------------------------------------------------------------------
if [ -d "$SESSION_DIR" ]; then
  echo "[Startup] Inspecting locks in $SESSION_DIR..."
  
  # DEBUG: List files to see if we have permission and if they exist
  # (Ignora erros se não encontrar nada para não poluir o log)
  ls -laR "$SESSION_DIR" 2>/dev/null | grep Singleton || echo "No Singleton files found."

  # METHOD 1: Explicit removal for known providers (Forceful)
  # Remove arquivos de trava que impedem o Chrome de iniciar após um crash
  echo "[Startup] Force removing locks for known providers..."
  rm -rf "$SESSION_DIR/chatgpt/SingletonLock" "$SESSION_DIR/chatgpt/SingletonCookie" "$SESSION_DIR/chatgpt/SingletonSocket"

  # METHOD 2: Recursive find and destroy (Catch-all)
  # Garante que limpamos tudo, mesmo se o diretório mudar
  echo "[Startup] Running recursive cleanup..."
  find "$SESSION_DIR" -name "SingletonLock" -exec rm -rf {} +
  find "$SESSION_DIR" -name "SingletonCookie" -exec rm -rf {} +
  find "$SESSION_DIR" -name "SingletonSocket" -exec rm -rf {} +
  
  echo "[Startup] Locks cleaned."
fi

# Clean up Xvfb lock
if [ -f "/tmp/.X99-lock" ]; then
  echo "[Startup] Removing stale Xvfb lock..."
  rm -f /tmp/.X99-lock
fi

# ----------------------------------------------------------------------
# 2. Start Services
# ----------------------------------------------------------------------
echo "[Startup] Launching Xvfb on $DISPLAY_PORT..."
Xvfb "$DISPLAY_PORT" -ac -screen 0 1280x1024x24 &

export DISPLAY="$DISPLAY_PORT"
echo "[Startup] Waiting for Xvfb..."
sleep 2

echo "[Startup] Launching Uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
